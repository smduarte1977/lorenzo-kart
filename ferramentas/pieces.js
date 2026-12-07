// Mesma regra usada no service worker: divide a fala em frases e normaliza.
function vozPieces(t){
  t=String(t).replace(/\s+/g,' ').trim();
  if(!t) return [];
  return t.split(/(?<=[.!?…;:])\s+/).map(vozKey).filter(Boolean);
}
function vozKey(p){
  p=p.replace(/^(?:\.\.\.|…|[.;:,])+\s*/,'').replace(/(?:\s*(?:\.\.\.|…|[.;:,]))+$/,'').trim();
  return /[\p{L}\p{N}]/u.test(p)?p:'';
}
function vozHash(s){let h=0x811c9dc5;for(let i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,0x01000193)>>>0}return h.toString(16).padStart(8,'0')}
if(typeof module!=='undefined') module.exports={vozPieces,vozKey,vozHash};
