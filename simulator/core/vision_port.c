#include "vision.h"
static uint8_t input[NV_SIZE], edges[NV_SIZE];
static nv_metrics result;
uint8_t *samples(void) { return input; }
uint8_t *edges_out(void) { return edges; }
unsigned light(void) { return result.luma; }
unsigned across(void) { return result.edges_x; }
unsigned down(void) { return result.edges_y; }
int inspect(unsigned count) { return nv_analyse(input,count,edges,&result); }
