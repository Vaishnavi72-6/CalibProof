(function () {
  "use strict";
  const data = window.CALIBPROOF_DATA, L = window.CalibLogic;
  const $ = id => document.getElementById(id);
  const fmt = n => Number(n).toLocaleString("en-US");
  const volt = uv => (uv / 1e6).toFixed(6).replace(/0+$/, "").replace(/\.$/, "") || "0";
  const text = (id, t) => { $(id).textContent = t; };
  function el(tag, contents, className) { const e=document.createElement(tag); if(contents!==undefined)e.textContent=contents; if(className)e.className=className; return e; }
  function empty(e) { e.replaceChildren(); }
  const cases = data.cases;
  let current = cases.find(c => c.case.case==="MCP_C16_O12_N0_offset_only") || cases[0], selected = new Set(current.selected || []), pairIndex = 0;
  const matched=cases.filter(c=>c.summary.lazy_status==="optimal"&&c.summary.explicit_status==="optimal");
  function reduction(a,b) { const x=matched.reduce((sum,c)=>sum+Number(c.summary[a]),0),y=matched.reduce((sum,c)=>sum+Number(c.summary[b]),0);return y ? ((1-x/y)*100).toFixed(1)+"%" : "N/A"; }
  text("mOptimal",data.verified[0]+"/"+cases.length);
  text("mMatch",data.verified[1]+"/"+matched.length);
  text("mSkip",data.verified[3]+" explicit budget skips");
  text("mClause",reduction("lazy_clauses","explicit_clauses"));
  text("mBytes",reduction("lazy_proof_bytes","explicit_proof_bytes"));
  text("source", "Evidence: "+data.source+" · Python "+data.python+" · "+data.repeats+" repetition(s) · "+data.machine);
  function renderList() {
    const family=$("family").value, q=$("search").value.toLowerCase().trim(), list=$("caseList");
    empty(list);
    const shown=cases.filter(c=>(family==="all"||c.case.family===family)&& (c.case.case+" "+c.case.profile).toLowerCase().includes(q));
    if(!shown.length){list.append(el("p","No matching cases.","source"));return;}
    if(!shown.includes(current)){current=shown[0];selected=new Set(current.selected||[]);pairIndex=0; renderCase();}
    for(const c of shown) {
      const b=el("button",c.case.case,"case-option");b.type="button";b.setAttribute("aria-current",String(c===current));
      b.append(el("small",c.summary.full_separated+"/15 separable · minimum "+(c.summary.lazy_minimum||"unresolved")));
      b.addEventListener("click",()=>{current=c;selected=new Set(c.selected||[]);pairIndex=0;renderList();renderCase();});
      const wrap=el("div");wrap.setAttribute("role","listitem");wrap.append(b);list.append(wrap);
    }
  }
  function renderStimuli() {
    empty($("stimuli"));empty($("rail"));
    for(const [i,x] of current.inputs_uv.entries()) {
      const b=el("button",volt(x)+" V","stimulus");b.type="button";b.setAttribute("aria-pressed",String(selected.has(i)));
      b.title="Candidate "+(i+1)+(current.code_intervals?" · ADC codes "+current.code_intervals[i].join("–"):"");
      b.onclick=()=>{selected.has(i)?selected.delete(i):selected.add(i);renderStimuli();};
      $("stimuli").append(b);
      const p=el("span",undefined,"point"+(selected.has(i)?" active":""));p.style.left=(x/current.case.setup.reference_uv*100)+"%";$("rail").append(p);
    }
    const n=selected.size,total=current.clauses.length,hits=L.hitCount([...selected],current.clauses);
    text("selectionCount",n+" / "+current.inputs_uv.length+" selected");
    text("coverageText",hits+" / "+total+" recorded necessary clauses hit");
    text("coverageHint", hits===total ? "Mask coverage alone does not certify pair separation." : "At least one necessary clause is missed: this selection cannot preserve all target distinctions.");
    $("progressFill").style.width=(total?100*hits/total:100)+"%";
    text("replayResult","Replay checks whether every subset smaller than the saved certified suite misses a recorded necessary clause.");
    $("replayResult").className="result";
  }
  function labelPair(p){return p.pair.map(s=>s.replaceAll("_"," ")).join(" / ");}
  function renderPair() {
    const p=current.full[pairIndex];empty($("pairEvidence"));
    if(!p)return;
    const out=$("pairEvidence");
    const status=p.status==="unsat"?"Separable (UNSAT)":p.status==="sat"?"Ambiguous (SAT)":"UNKNOWN";
    out.append(el("strong",status));out.append(el("p",labelPair(p)));
    if(p.status==="unsat"){
      const c=p.certificate||[];
      out.append(el("p",fmt(c.length)+" full-pool rectangle proof records. The Python verifier checks the saved proof."));
    } else if(p.witness){
      out.append(el("p","Constant offsets: "+p.witness.offset_a+" / "+p.witness.offset_b+". A feasible common output vector exists."));
      const div=el("div",undefined,"scroll"), table=el("table"),thead=el("thead"),tr=el("tr");
      ["V","ADC A","ADC B","Output"].forEach(h=>tr.append(el("th",h)));thead.append(tr);table.append(thead);
      const tbody=el("tbody");
      p.witness.observations.forEach(o=>{const r=el("tr");[volt(o.input_uv),o.adc_code_a,o.adc_code_b,o.output_code].forEach(v=>r.append(el("td",String(v))));tbody.append(r);});
      table.append(tbody);div.append(table);out.append(div);
    }
    [...$("pairs").children].forEach((b,i)=>b.setAttribute("aria-current",String(i===pairIndex)));
    $("pairDetail").value=String(pairIndex);
  }
  function renderPairs(){
    empty($("pairs"));empty($("pairDetail"));
    current.full.forEach((p,i)=>{
      const b=el("button","P"+(i+1),"pair"+(p.status==="sat"?" ambiguous":""));
      b.type="button";b.title=labelPair(p)+" · "+p.status;b.setAttribute("aria-label","Pair "+(i+1)+": "+b.title);b.onclick=()=>{pairIndex=i;renderPair();};$("pairs").append(b);
      const option=el("option",labelPair(p));option.value=String(i);$("pairDetail").append(option);
    });
    renderPair();
  }
  function baseline() {
    const s=current.summary,out=$("baseline");empty(out);
    function row(name,value) {const r=el("div",undefined,"baseline-row");r.append(el("span",name),el("strong",value));out.append(r);}
    row("Lazy certified minimum",s.lazy_minimum||s.lazy_status);
    row("Explicit exact minimum",s.explicit_status==="optimal"?s.explicit_minimum:s.explicit_status==="skipped"?"Budget skip":s.explicit_status);
    row("Greedy feasible",s.greedy_status==="feasible"?s.greedy_size:s.greedy_status);
    if(current.timing)row("Explicit / lazy runtime",Number(current.timing.explicit_over_lazy).toFixed(2)+"×");
    if(s.explicit_status==="optimal"){
      const max=Math.max(Number(s.lazy_clauses),Number(s.explicit_clauses),1);
      for (const [name,num,cls] of [["Lazy clauses",Number(s.lazy_clauses),"lazy"],["Explicit clauses",Number(s.explicit_clauses),""]]) {
        const r=el("div",undefined,"bar-row"),heading=el("div");heading.append(el("span",name),el("strong",fmt(num)));r.append(heading);
        const bar=el("div",undefined,"bar "+cls),fill=el("span");fill.style.width=(num/max*100)+"%";bar.append(fill);r.append(bar);out.append(r);
      }
    } else if(s.explicit_reason) out.append(el("p",s.explicit_reason.replaceAll("_"," ")+": skipped, not an incorrect decision.","sub"));
    empty($("trace"));current.iterations.forEach((it,i)=>{
      $("trace").append(el("div","Step "+(i+1)+" · {"+it.candidate_indices.map(j=>volt(current.inputs_uv[j])+" V").join(", ")+"} · +"+it.clauses_added+" clauses"));
    });
  }
  function renderCase() {
    const s=current.summary,c=current.case;
    text("caseFamily",c.family==="synthetic"?"Synthetic":"Datasheet-informed simulation");
    text("caseTitle",c.case);
    text("configuration",s.adc_bits+"-bit ADC · C"+s.coefficient_bits+" / O"+s.output_bits+" fractional bits · ±"+s.noise_uv+" µV input perturbation · offset ±"+c.offset_bound+" · "+c.profile);
    text("separated",s.full_separated+"/15");
    text("vmax",volt(c.setup.reference_uv)+" V");
    $("restore").disabled=current.selected===null;$("replay").disabled=current.selected===null;
    renderStimuli();renderPairs();baseline();
  }
  $("family").onchange=renderList;$("search").oninput=renderList;
  $("pairDetail").onchange=e=>{pairIndex=Number(e.target.value);renderPair();};
  $("restore").onclick=()=>{selected=new Set(current.selected||[]);renderStimuli();};
  $("clear").onclick=()=>{selected.clear();renderStimuli();};
  $("replay").onclick=()=> {
    const r=L.lowerBound(current.inputs_uv.length,current.selected,current.clauses);
    const expected=current.verification?.lower_bound_subsets_checked;
    const ok=r.ok&&r.checked===expected;
    $("replayResult").className="result "+(ok?"pass":"fail");
    text("replayResult",ok?"Lower-bound replay passed: "+fmt(r.checked)+" smaller subsets excluded; the saved "+current.selected.length+"-stimulus suite hits all "+current.clauses.length+" masks. Full mathematical proof: Python verifier.":"Lower-bound replay did not match the saved result. Run the Python verifier.");
  };
  renderList();renderCase();
})();
