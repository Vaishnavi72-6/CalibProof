/* Browser-only replay of a recorded hitting-set lower bound, not analog arithmetic. */
(function (root) {
  "use strict";
  function maskOf(indices) { return indices.reduce((m, i) => m | (1 << i), 0); }
  function hitCount(indices, clauses) {
    const mask = maskOf(indices);
    return clauses.filter(c => (mask & maskOf(c.rejecting_indices)) !== 0).length;
  }
  function lowerBound(n, selected, clauses) {
    if (!Number.isInteger(n) || n < 1 || n > 25 || !Array.isArray(selected)) throw Error("Invalid case");
    const valid = xs => Array.isArray(xs) && xs.every(i => Number.isInteger(i) && i >= 0 && i < n) && new Set(xs).size === xs.length;
    if (!valid(selected) || clauses.some(c => !valid(c.rejecting_indices) || !c.rejecting_indices.length)) throw Error("Invalid indices");
    const masks = clauses.map(c => maskOf(c.rejecting_indices));
    const hits = m => masks.every(c => (m & c) !== 0);
    let checked = 0, counterexample = null, budgetExceeded = false;
    function visit(start, remaining, chosen, mask) {
      if (counterexample !== null || budgetExceeded) return;
      if (!remaining) {
        if (checked >= 200000) { budgetExceeded = true; return; }
        checked++;
        if (hits(mask)) counterexample = chosen.slice();
        return;
      }
      for (let i = start; i <= n - remaining; i++) visit(i+1, remaining-1, [...chosen,i], mask | (1<<i));
    }
    for (let k=0; k<selected.length; k++) visit(0,k,[],0);
    return {ok: hits(maskOf(selected)) && counterexample === null && !budgetExceeded, checked, counterexample, budgetExceeded,
            selectedHits: hits(maskOf(selected))};
  }
  const api = {maskOf,hitCount,lowerBound};
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.CalibLogic = api;
})(typeof window !== "undefined" ? window : globalThis);
