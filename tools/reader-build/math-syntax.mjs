/* Formula ranges are protected during term/Markdown annotation; the Python
 * site finalizer performs strict validation and actual KaTeX rendering.
 * Match the conservative delimiter boundaries in tools/blog/math_syntax.py.
 */
export function mathRanges(s, ignored=[]) {
  if (!s.includes("$") && !s.includes("\\(") && !s.includes("\\[")) return [];
  const excluded=[...ignored,...Array.from(s.matchAll(/(?:https?:\/\/|www\.)[^\s<>]+/gi),m=>[m.index,m.index+m[0].length])];
  const escaped=pos=>{
    let n=0;while(pos>0 && s[pos-1]==="\\"){n++;pos--;}return n%2===1;
  };
  let i=0;const out=[];
  while(i<s.length) {
    const skip=excluded.find(([a,b])=>a<=i&&i<b);
    if(skip){i=skip[1];continue;}
    const op=["\\(","\\[","$$","$"].find(x=>s.startsWith(x,i)&&!escaped(i));
    if(!op){i++;continue;}
    const endDelim={"\\(":"\\)","\\[":"\\]","$$":"$$","$":"$"}[op];
    const start=i+op.length;
    if(op==="$"&&(start>=s.length||/\s/.test(s[start])||(i>0&&/[A-Za-z0-9_/$=&%:#.-]/.test(s[i-1])))){i++;continue;}
    let j=start;
    do {j=s.indexOf(endDelim,j);if(j===-1||!escaped(j))break;j+=endDelim.length;}while(true);
    if(j<0){i+=op.length;continue;}
    const body=s.slice(start,j),end=j+endDelim.length;
    if(op==="$"&&(!body||/\s$/.test(body)||body.includes("\n")||(end<s.length&&/[A-Za-z0-9_${]/.test(s[end]))||/^[0-9][0-9.,]*$/.test(body.trim())||/^\d[\d.,]*\s+[A-Za-z\u4e00-\u9fff]/.test(body.trim()))){
      i++;continue;
    }
    if(body.trim())out.push([i,end]);
    i=end;
  }
  return out;
}

export function protectMath(s, transform) {
  s=String(s == null ? "" : s);
  let token="READERMATHPROTECTED";
  while(s.includes(token))token+="Z";
  const ignored=Array.from(s.matchAll(/`[^`\n]+`/g),m=>[m.index,m.index+m[0].length]);
  const ranges=mathRanges(s,ignored),saved=[];
  let pos=0,masked="";
  for(const [start,end] of ranges){
    masked+=s.slice(pos,start)+token+saved.length+"END";saved.push(s.slice(start,end));pos=end;
  }
  let result=transform(masked+s.slice(pos));
  // The transform includes escaping; append math using the same HTML escaping.
  saved.forEach((v,i)=>{result=result.replace(token+i+"END",()=>v.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"));});
  return result;
}
