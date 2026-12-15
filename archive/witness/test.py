from itertools import combinations,product
for n in (5,6):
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
  for a,b in combinations([i for i,v in enumerate(c) if v<2],2):
   d=[v+(i in (a,b)) for i,v in enumerate(c)]
   if min(d)>=len(p)+3-n:yield from gen(p+[(a,b)],d)
 P=list(gen([],[0]*n));print(n,len(P),sum(map(leak,P)))
