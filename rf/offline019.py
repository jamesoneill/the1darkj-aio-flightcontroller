"""Linux-only isolation for a pre-provisioned PlatformIO dependency cache."""
import ctypes
import errno
import hashlib
import json
from pathlib import Path
import shutil
import socket


def block_network():
    # Refuse all socket creation in the complete build process tree.
    libc = ctypes.CDLL('libseccomp.so.2')
    ptr, u, i = ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int
    libc.seccomp_init.argtypes, libc.seccomp_init.restype = [u], ptr
    libc.seccomp_rule_add.argtypes = [ptr, u, i, u]
    libc.seccomp_load.argtypes = [ptr]
    libc.seccomp_release.argtypes = [ptr]
    ctx = libc.seccomp_init(0x7fff0000)
    if not ctx:
        raise RuntimeError('seccomp unavailable')
    try:
        for name in [b'socket',b'connect',b'io_uring_setup']:
            nr = libc.seccomp_syscall_resolve_name(name)
            if nr < 0 or libc.seccomp_rule_add(ctx, 0x50000 | errno.EPERM, nr, 0):
                raise RuntimeError('Cannot deny '+name.decode())
        if libc.seccomp_load(ctx):
            raise RuntimeError('Filter not active')
    finally:
        libc.seccomp_release(ctx)
    for family in (socket.AF_INET, socket.AF_INET6):
        try:
            with socket.socket(family): pass
        except PermissionError:
            continue
        raise RuntimeError('Expected an offline sandbox')


def tree(path):
    h = hashlib.sha256()
    for file in sorted(path.rglob('*')):
        if file.is_symlink():
            raise ValueError('Unqualified library symlink')
        if file.is_file():
            h.update(file.relative_to(path).as_posix().encode()+b'\0')
            h.update(hashlib.sha256(file.read_bytes()).digest())
    return h.hexdigest()


def seed(folder, versions, libs):
    locked=json.loads(Path(__file__).with_name('offline019.lock.json').read_text())
    if set(locked)!=set(versions):
        raise ValueError('Library set changed')
    for name,version in versions.items():
        path=libs/(name+'@'+version)/name
        if tree(path)!=locked[name]:
            raise ValueError('Unexpected library contents '+name)
        shutil.copytree(path, folder/name)
        if tree(folder/name)!=locked[name]:
            raise ValueError('Staged library changed '+name)
    return locked
