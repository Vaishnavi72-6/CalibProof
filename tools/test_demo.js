/* No-dependency test for browser computation and UI logic.
   This lightweight DOM double checks events, not rendered CSS/layout. */
const assert = require("node:assert/strict"), fs = require("node:fs"), vm = require("node:vm"), path = require("node:path");
const dir = path.join(__dirname, "..", "docs");
const code = name => fs.readFileSync(path.join(dir,name),"utf8");
const L = require(path.join(dir,"logic.js"));
const ctx = {window:{}}; vm.createContext(ctx);vm.runInContext(code("data.js"),ctx);
const data = ctx.window.CALIBPROOF_DATA;
for (const c of data.cases) if(c.selected!==null) {
  const r = L.lowerBound(c.inputs_uv.length,c.selected,c.clauses);
  assert(r.ok,c.case.case);
  assert.equal(r.checked,c.verification.lower_bound_subsets_checked);
}
assert(!L.lowerBound(3,[0,1],[{rejecting_indices:[0]}]).ok);
assert.equal(L.hitCount([0],[{rejecting_indices:[0]},{rejecting_indices:[1]}]),1);
class Node {
  constructor(tag){this.tagName=tag;this.children=[];this.attrs={};this.style={};this.className="";this._text="";this.value="";}
  get textContent(){return this._text+this.children.map(x=>x.textContent).join("");}
  set textContent(value){this._text=String(value);this.children=[];}
  append(...nodes){this.children.push(...nodes.map(x=>typeof x==="string"?Object.assign(new Node("#text"),{textContent:x}):x));}
  replaceChildren(...nodes){this._text="";this.children=nodes;}
  setAttribute(k,v){this.attrs[k]=v;}
  addEventListener(name,fn){this["on"+name]=fn;}
  click(){this.onclick?.({target:this});}
}
const nodes = Object.fromEntries([...code("index.html").matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new Node("unknown")]));
nodes.family.value="all";
const document = {getElementById:id=>nodes[id],createElement:tag=>new Node(tag)};
ctx.window.CalibLogic=L;ctx.document=document;
vm.runInContext(code("app.js"),ctx);
assert.equal(nodes.mOptimal.textContent,data.verified[0]+"/"+data.cases.length);
assert.equal(nodes.caseList.children.length,data.cases.length);
const srcCase=data.cases.find(c=>c.case.case===nodes.caseTitle.textContent);
assert(srcCase);
if(srcCase.selected!==null) {
  nodes.clear.click();assert(nodes.coverageText.textContent.startsWith("0 / "));
  nodes.restore.click();assert(nodes.selectionCount.textContent.startsWith(srcCase.selected.length+" / "));
  nodes.replay.click();assert(nodes.replayResult.textContent.includes("Lower-bound replay passed"));
}
const satIndex=srcCase.full.findIndex(x=>x.status==="sat");
if(satIndex>=0){nodes.pairDetail.value=String(satIndex);nodes.pairDetail.onchange({target:nodes.pairDetail});assert(nodes.pairEvidence.textContent.includes("common output vector exists"));}
nodes.family.value="synthetic";nodes.family.onchange();
assert.equal(nodes.caseList.children.length,data.cases.filter(c=>c.case.family==="synthetic").length);
nodes.search.value="no-such-case";nodes.search.oninput();
assert(nodes.caseList.textContent.includes("No matching cases"));
console.log("All loaded optimal lower bounds and UI event smoke checks passed ("+data.cases.length+" cases). CSS/layout not tested.");
