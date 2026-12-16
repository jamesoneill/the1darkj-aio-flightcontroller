"""Restricted Keil-style frontend for Bluejay A/X. Emit as31 input, never an install image."""
import ast
import operator
import re


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


BINARY = {ast.Mult: operator.mul, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
          ast.Add: operator.add, ast.Sub: operator.sub, ast.LShift: operator.lshift,
          ast.RShift: operator.rshift}
COMPARE = {ast.Gt: operator.gt, ast.GtE: operator.ge, ast.Lt: operator.lt,
           ast.Eq: operator.eq, ast.NotEq: operator.ne}


class Lower:
    def __init__(self, src, dt, pwm):
        self.src = src.resolve()
        self.syms = dict(ESCNO=1, MCU_TYPE=2, DEADTIME=dt, PWM_FREQ=pwm)
        self.macros, self.alias, self.lit = {}, {}, {}
        self.out = []
        self.expansions = 0
        self.generic = set()
        self.files = set()

    def calc(self, expr):
        s = re.sub(r'\b([0-9][A-F0-9]*)H\b', r'0x\1', expr.upper())
        s = re.sub(r'\b([01]+)B\b', r'0b\1', s)
        s = re.sub(r'(?<![!><=])=(?!=)', '==', s).replace('/', '//')
        for key, val in [('SHL', '<<'), ('SHR', '>>'), ('MOD', '%'), ('NOT', '~'),
                         ('OR', 'or'), ('AND', 'and')]:
            s = re.sub(r'\b'+key+r'\b', val, s)

        def read(n):
            if isinstance(n, ast.Name):
                return self.syms[n.id]
            if isinstance(n, ast.Constant):
                return ord(n.value) if isinstance(n.value, str) else n.value
            if isinstance(n, ast.UnaryOp):
                return {ast.USub: operator.neg, ast.Invert: operator.invert}[type(n.op)](read(n.operand))
            if isinstance(n, ast.Compare) and len(n.ops) == 1:
                return int(COMPARE[type(n.ops[0])](read(n.left), read(n.comparators[0])))
            if isinstance(n, ast.BoolOp):
                return int((any if isinstance(n.op, ast.Or) else all)(read(i) for i in n.values))
            if isinstance(n, ast.Call) and len(n.args) == 1:
                return (read(n.args[0]) >> {'HIGH': 8, 'LOW': 0}[n.func.id]) & 255
            if isinstance(n, ast.BinOp):
                return BINARY[type(n.op)](read(n.left), read(n.right))
            raise ValueError(expr)
        return read(ast.parse(s, mode='eval').body)

    def value(self, s):
        if '.' in s:
            base, bit = map(self.calc, s.split('.'))
            check(0 <= bit < 8 and (32 <= base < 48 or 128 <= base <= 248 and base%8 == 0), s)
            return bit + (base if base >= 128 else (base - 32)*8)
        return self.calc(s)

    def operand(self, raw, wide):
        s = raw.strip().upper()
        if s.startswith('@'):
            return '@'+self.alias.get(s[1:], s[1:])
        s = self.alias.get(s, s)
        if re.fullmatch('A|AB|C|DPTR|R[0-7]', s):
            return s
        if '$' in s:
            check(s in ('$', '($+4)', '($+5)', '($+6)'), s)
            return s.replace('$','*')
        pre = '#' if s.startswith('#') else ''
        expr = s[len(pre):]
        try:
            n = self.value(expr)
        except KeyError:
            # Code labels and forward references remain symbolic through both as31 passes.
            expr = re.sub(r'\b([0-9][A-F0-9]*)H\b', r'0x\1', expr)
            return pre+re.sub(r'\b[A-Z_]\w*', lambda m:'L_'+m[0], expr)
        limit = 65536 if wide or not pre else 256
        check(-limit <= n < limit, raw)
        return pre+str(n % limit)

    def include(self, path):
        p = path.resolve()
        if not p.exists():
            p = self.src/'Settings'/p.name if p.name == 'BluejaySettings.asm' else self.src/p.name
        check(p.is_relative_to(self.src), 'outside source')
        self.files.add(str(p.relative_to(self.src)))
        lines = [s.partition(';')[0].strip() for s in p.read_text(encoding='latin1').splitlines()]
        self.process([s for s in lines if s], p.parent)

    def expand(self, name, params, folder):
        keys, body = self.macros[name]
        args = [v.strip() for v in params.split(',')] if params else []
        check(len(keys) == len(args), (name, params))
        sub = {key: str(self.calc(v[1:])) if v.startswith('%') else v for key,v in zip(keys,args)}
        self.expansions += 1
        rows = []
        for row in body:
            if row.startswith('LOCAL '):
                for key in row.split()[1:]:
                    sub[key] = f'M{self.expansions}_{key}'
            else:
                rows.append(re.sub(r'&\w+|\b\w+', lambda m:sub.get(m[0].lstrip('&'),m[0]),row))
        self.process(rows, folder)

    def process(self, lines, folder):
        cond = []
        rows = iter(lines)
        for line in rows:
            pieces = line.split(maxsplit=1)
            op = pieces[0].upper()
            param = pieces[1] if len(pieces) == 2 else ''
            active = all(branch for branch, _ in cond)
            if op in ('IF','$IF','ELSEIF','ELSE'):
                used = False
                if op.startswith('ELSE'):
                    _, used = cond.pop()
                selected = False
                if not used and all(branch for branch,_ in cond):
                    if op == '$IF':
                        check(param.startswith('NOT CUSTOM_'), param)
                        selected = True  # Unmodified BB51 A has no custom overrides.
                    else:
                        selected = op == 'ELSE' or bool(self.calc(param))
                cond.append((selected,used or selected))
                continue
            if op in ('ENDIF','$ENDIF'):
                cond.pop()
                continue
            if not active:
                continue
            if op == '$INCLUDE':
                p = param.strip('()').replace('\\','/')
                q = folder/p
                self.include(q if q.exists() else self.src/p)
                continue
            if param.startswith('MACRO'):
                body = []
                for row in rows:
                    if row == 'ENDM':
                        break
                    body.append(row)
                self.macros[op] = (param[5:].replace(',', ' ').split(),body)
                continue
            if op in self.macros:
                self.expand(op,param,folder)
                continue
            if op in ('DSEG','ISEG','CSEG'):
                self.segment = op
                location = self.calc(param.split()[1])
                if op == 'CSEG':
                    self.out.append('.org '+str(location))
                else:
                    self.ram = location
                continue
            if op.endswith(':'):
                if self.segment != 'CSEG':
                    check(param.startswith('DS '), line)
                    self.syms[op[:-1]] = self.ram
                    self.ram += int(param.split()[1])
                    continue
                self.out.append('L_'+op)
                if not param:
                    continue
                check(param.startswith('DB '), line)
                data = []
                for atom in map(str.strip, param[3:].split(',')):
                    if atom.startswith('"'):
                        data.extend(atom[1:-1].encode('ascii'))
                    else:
                        data.append(self.value(atom))
                self.out.append('.byte '+','.join(map(str,data)))
                continue
            if m := re.match(r'(EQU|DATA|BIT|LIT)\s+(.+)',param):
                val = m[2].upper()
                if m[1] == 'LIT':
                    self.lit[op] = val.strip("'")
                elif re.fullmatch('R[0-7]',val):
                    self.alias[op] = val
                else:
                    self.syms[op] = self.value(val)
                continue
            op = self.lit.get(op,op)
            if op in ('CALL','JMP') and not param.startswith('@'):
                self.generic.add(len(self.out))
                op = "L"+op
            if op == 'END':
                op = '.end'
            args = [self.operand(arg,param.upper().startswith('DPTR')) for arg in param.split(',')] if param else []
            self.out.append(op+' '+','.join(args))
        check(not cond, 'unclosed IF')

    def emit(self):
        self.include(self.src/'Bluejay.asm')
        return '\n'.join(self.out)+'\n'

    def relax(self, listing):
        """A first as31 listing gives unrelaxed PCs. Shrink generic branches in the application segment."""
        # Preserve long vectors across segments. Verify the result against every release byte.
        pcs = iter(int(line[:4],16) for line in listing.splitlines()
                   if re.match(r'^[A-F0-9]{4}: (02|12) ',line) and
                   re.search(r'\sL(?:CALL|JMP) ',line))
        shrink = 0
        known = {}
        result = []
        for i,line in enumerate(self.out):
            if line.endswith(':'):
                known[line[:-1]] = shrink
            if line.startswith(('LCALL ', 'LJMP ')):
                orig = next(pcs)
                name = line.split()[1]
                if i in self.generic and 128 <= orig < 0x2ffd:
                    before = re.search(f'^{orig:04X}: .. (..) (..) ',listing,re.M)
                    dest = int(before[1]+before[2],16)-known.get(name,shrink)
                    pc = orig-shrink+2
                    if line.startswith('LJMP') and -128 <= dest-pc < 128:
                        line = 'SJMP '+name
                        shrink += 1
                    elif pc >> 11 == dest >> 11:
                        line = 'A'+line[1:]
                        shrink += 1
            result.append(line)
        check(next(pcs,None) is None,'unmatched instruction')
        return '\n'.join(result)+'\n'
