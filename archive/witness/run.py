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
  for a,b in combinations([i for i,v in enumerate(c) if v<C[i]],2):
   d=[v+(i in (a,b)) for i,v in enumerate(c)]
   if all(C[i]-v<=n-len(p)-1 for i,v in enumerate(d)):yield from gen(p+[(a,b)],d)
 from collections import Counter
 for C in product(range(1,5),repeat=n):
  if sum(C)!=10:continue
  P=list(gen([],[0]*n));L=list(map(leak,P));k=sum(L)
  if k<.22*len(P) or len(P)<40:continue
  for s in (-1,1):
   for t in range(-4,9):
    A=Counter((sum(s*i+t in p[i] for i in range(n)),l) for p,l in zip(P,L))
    loss=sum(A[x,0]*A[x,1] for x in range(6))
    if loss<.45*k*(len(P)-k):print(round(loss/k/(len(P)-k),3),C,len(P),k,s,t,A)
