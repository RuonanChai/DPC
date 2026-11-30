#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
static uint64_t T[8][256];
int main(int c,char**v){ for(int i=0;i<256;i++){uint64_t r=i;for(int j=0;j<8;j++) r=(r&1)?(r>>1)^0xC96C5795D7870F42ULL:r>>1;T[0][i]=r;} for(int i=0;i<256;i++)for(int k=1;k<8;k++)T[k][i]=(T[k-1][i]>>8)^T[0][T[k-1][i]&255];
 for(int f=1;f<c;f++){FILE*p=fopen(v[f],"rb");static unsigned char b[1<<22];uint64_t r=~0ULL;size_t n;unsigned long long tot=0;while((n=fread(b,1,sizeof b,p))>0){tot+=n;size_t i=0;for(;i+8<=n;i+=8){uint64_t w;__builtin_memcpy(&w,b+i,8);w^=r;r=T[7][w&255]^T[6][(w>>8)&255]^T[5][(w>>16)&255]^T[4][(w>>24)&255]^T[3][(w>>32)&255]^T[2][(w>>40)&255]^T[1][(w>>48)&255]^T[0][w>>56];}for(;i<n;i++)r=T[0][(r^b[i])&255]^(r>>8);}fclose(p);printf("%s %llu %llu\n",v[f],tot,(unsigned long long)~r);} }
