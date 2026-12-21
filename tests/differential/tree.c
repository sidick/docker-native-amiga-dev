#include <stdio.h>
#include <stdlib.h>
#include <string.h>
struct node { int key; struct node *l, *r; };
static struct node *ins(struct node *n, int k){
  if(!n){ n = malloc(sizeof *n); n->key=k; n->l=n->r=0; return n; }
  if(k < n->key) n->l = ins(n->l,k); else n->r = ins(n->r,k);
  return n;
}
static int depth(const struct node *n){ int a,b; if(!n) return 0; a=depth(n->l); b=depth(n->r); return 1+(a>b?a:b); }
static unsigned hash(const char *s){ unsigned h=5381; while(*s) h=h*33u+(unsigned char)*s++; return h; }
int main(void){
  struct node *t=0; int i;
  for(i=0;i<200;i++) t=ins(t,(i*7919)%1009);
  printf("depth=%d hash=%u len=%u\n", depth(t), hash("amiga"), (unsigned)strlen("native"));
  return 0;
}
