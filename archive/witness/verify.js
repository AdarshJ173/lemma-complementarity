const elements={};let document={getElementById:id=>elements[id]??={},querySelectorAll:()=>[]}
const $=id=>document.getElementById(id),R=[4,3,1,3,2],C=[3,1,2,4,3],P=[],idx=[0,1,2,3,4]
function path(g){
let q=idx.filter(j=>g[j]).map(j=>[j]),seen=new Set()
while(q.length){let a=q.shift(),k=a.at(-1);if(seen.has(k))continue;seen.add(k);if(k>=20)return a
for(let j of [k-5,k+5,k-1,k+1])if(g[j]&&(Math.abs(k-j)==5||Math.floor(j/5)==Math.floor(k/5)))q.push(a.concat(j))}
return []}
function build(i,g,c){
if(i===5){let d=[Array(9).fill(0),Array(9).fill(0)]
g.forEach((v,k)=>{let x=k%5,y=Math.floor(k/5);d[0][x+y]+=v;d[1][x-y+4]+=v})
P.push({g,path:path(g),d:d.map(a=>a.join(' '))});return}
for(let m=0;m<32;m++){let row=idx.map(j=>(m>>j)&1),left=c.map((v,j)=>v-row[j])
if(row.reduce((a,b)=>a+b)===R[i]&&left.every(v=>v>=0&&v<=4-i))build(i+1,g.concat(row),left)}}
build(0,[],C)
const group=(p,s)=>P.filter(x=>x.d[s]===p.d[s]),mixed=a=>a.some(x=>x.path.length)&&a.some(x=>!x.path.length)
let demo=P.findIndex(p=>p.path.length&&mixed(group(p,0))&&!mixed(group(p,1)))
$('pick').innerHTML=P.map((p,i)=>'<option value="'+i+'">Sample '+(i+1)+'</option>').join('')
$('pick').value=Math.max(0,demo)
function card(p){
let cells='<i></i>'+C.map(v=>'<i>'+v+'</i>').join('')
p.g.forEach((v,k)=>{if(k%5===0)cells+='<i>'+R[k/5|0]+'</i>';cells+='<i class="'+(p.path.includes(k)?'path':v?'void':'solid')+'"></i>'})
return '<article><b>'+(p.path.length?'Open path':'Blocked')+'</b> · #'+(1+P.indexOf(p))+'<div class="grid">'+cells+'</div></article>'}
function scan(s){
let p=P[+$('pick').value],a=s<0?P:group(p,s),n=a.filter(x=>x.path.length).length
$('pair').innerHTML=[a.find(x=>!x.path.length),a.find(x=>x.path.length)].filter(Boolean).map(card).join('')
$('result').innerHTML=(s<0?'Two views': 'Diagonal counts &nbsp; '+p.d[s])+'<br>'+a.length+' compatible grids · '+n+' open · '+(a.length-n)+' blocked<br><strong>'+(mixed(a)?'Still ambiguous':n?'Settled — open path':'Settled — blocked')+'</strong>'
document.querySelectorAll('button').forEach((b,i)=>b.className=i===s?'on':'')}
$('pick').onchange=()=>scan(-1)
$('stats').innerHTML=[0,1].map(s=>'<p>Scan '+ 'AB'[s]+' produces '+new Set(P.map(p=>p.d[s])).size+' distinct readings and settles <strong>'+P.filter(p=>!mixed(group(p,s))).length+' of '+P.length+'</strong> cases.</p>').join('')
scan(-1)
console.log(demo,elements.stats.innerHTML);for(let s of [-1,0,1]){scan(s);console.log(elements.result.innerHTML)}
