from itertools import combinations,product
for n in (5,):
 def leak(p):
  seen=set();q=[(0,j) for j in p[0]]
  while q:
   i,j=q.pop()
   if i==n-1:return 1
   if (i,j) in seen:continue
   seen.add((i,j))
   q.extend((x,y) for x,y in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)) if 0<=x<n and y in p[x])
  return 0
 def gen(p,c):
  if len(p)==n:yield p;return
  for row in combinations([i for i,v in enumerate(c) if v<C[i]],R[len(p)]):
   d=[v+(i in row) for i,v in enumerate(c)]
   if all(C[i]-v<=n-len(p)-1 for i,v in enumerate(d)):yield from gen(p+[row],d)
 from collections import defaultdict
 import random,math,json
 random.seed(2)
 for _ in range(5000):
  R,C=[random.choices([1,2,3,4],k=5) for j in range(2)]
  if sum(R)!=sum(C):continue
  P=list(gen([],[0]*n));L=list(map(leak,P))
  if len(P)<30 or min(sum(L),len(P)-sum(L))<10:continue
  results=[]
  for s in (-1,1):
   D=defaultdict(lambda:[0,0])
   for p,l in zip(P,L):D[tuple(sum(s*i+t in p[i] for i in range(n)) for t in (range(9) if s==-1 else range(-4,5)))][l]+=1
   results.append((sum(a+b for a,b in D.values() if a*b),sum(sum(v)*math.log(sum(v)) for v in D.values()),len(D)))
  a,b=results
  if a[0]>b[0]+8 and a[1]<b[1]:
   print(R,C,len(P),sum(L),results);json.dump(list(zip(P,L)),open('work/p.json','w'));break
