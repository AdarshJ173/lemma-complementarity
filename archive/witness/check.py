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
 from collections import defaultdict
 for C in [(2,2,2,2,2),(1,1,4,3,1)]:
  P=list(gen([],[0]*n))
  for s in (-1,1):
   D=defaultdict(lambda:[0,0])
   for p in P:D[tuple(sum(s*i+t in p[i] for i in range(n)) for t in (range(9) if s==-1 else range(-4,5)))][leak(p)]+=1
   print(C,s,len(D),sum(a+b for a,b in D.values() if a*b),sum(b for a,b in D.values() if not a),max(b for a,b in D.values() if not a))
