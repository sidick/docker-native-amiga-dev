#include <stdio.h>
static double poly(double x){ return ((3.0*x+2.0)*x-1.0)*x+0.5; }
static float mix(float a,float b,float t){ return a+(b-a)*t; }
static long long mulacc(long long a,long long b,long long c){ return a*b+c; }
static unsigned divmod(unsigned a,unsigned b){ return a/b+a%b; }
int main(void){
  long long m = mulacc(123456789LL, 987654321LL, 42LL);
  printf("poly=%d mix=%d mul=%ld%09ld divmod=%u\n", (int)(poly(2.5)*1000), (int)(mix(1.0f,9.0f,0.25f)*1000),
         (long)(m/1000000000LL), (long)(m%1000000000LL), divmod(1000003u, 97u));
  return 0;
}
