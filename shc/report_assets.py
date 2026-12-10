"""CSS and JavaScript embedded in the HTML report, so the report is one self-contained file."""

STYLE = """
:root{--text:#1a1a1a;--muted:#5c5c5c;--rule:#d9d9d9;--high:#b3261e;--mid:#5c5c5c;--lowc:#9a9a9a}
*{box-sizing:border-box}
[hidden]{display:none!important}
body{margin:0;background:#fff;color:var(--text);font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:56rem;margin:0 auto;padding:2rem 1rem 3rem}
code{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:.85em}
h1{font-size:1.5rem;font-weight:600;margin:0;padding-bottom:.5rem;border-bottom:2px solid var(--text)}
.meta{margin:.4rem 0 0;color:var(--muted);font-size:.85rem}
.summary{margin:1.25rem 0 1rem}
.bar{display:flex;gap:2px;height:6px}
.seg{display:block}
.seg.high{background:var(--high)}
.seg.medium{background:var(--mid)}
.seg.low{background:var(--lowc)}
.stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));margin-top:.5rem}
.stat{padding:0 .75rem;border-left:1px solid var(--rule);color:var(--muted);font-size:.85rem}
.stat:first-child{padding-left:0;border-left:0}
.stat b{display:block;font-size:1.5rem;font-weight:600;color:var(--text)}
.stat.high b{color:var(--high)}
#controls{display:flex;gap:1rem;align-items:center;border-top:1px solid var(--rule);padding:.5rem 0}
#controls button{all:unset;cursor:pointer;color:var(--muted);font-size:.9rem}
#controls button[aria-pressed="true"]{color:var(--text);font-weight:600;text-decoration:underline;text-underline-offset:4px}
#controls button:focus-visible{outline:2px solid var(--text);outline-offset:3px}
#q{flex:1;min-width:0;font:inherit;font-size:.9rem;border:0;border-bottom:1px solid var(--rule);padding:.25rem 0;background:transparent;color:var(--text)}
.group h2{font-size:.85rem;font-weight:500;color:var(--muted);margin:1.5rem 0 .25rem}
.group ul{list-style:none;margin:0;padding:0}
.finding{display:grid;grid-template-columns:1.25rem minmax(0,1fr);padding:.6rem 0;border-top:1px solid var(--rule)}
.mark{font-size:.75rem;padding-top:.3rem;color:var(--muted)}
.group[data-severity="high"] .mark{color:var(--high)}
.finding strong{font-weight:600;overflow-wrap:anywhere}
.finding p{margin:0;color:var(--muted);font-size:.9rem;overflow-wrap:anywhere}
.empty,#none{color:var(--muted)}
footer{margin-top:2rem;color:var(--muted);font-size:.8rem}
@media (min-width:48rem){.finding{grid-template-columns:1.25rem 11rem 11rem minmax(0,1fr);column-gap:.75rem;align-items:baseline}.mark{padding-top:0}.finding>div,.finding p{display:contents}.finding code{overflow-wrap:anywhere}.finding span{color:var(--muted);font-size:.9rem;overflow-wrap:anywhere}}
@media print{body{font-size:11pt;color:#000}main{padding:0;max-width:none}#controls{display:none}.finding{break-inside:avoid}}
"""

SCRIPT = """
(function () {
  var nav = document.getElementById("controls");
  var box = document.getElementById("q");
  var none = document.getElementById("none");
  var groups = [].slice.call(document.querySelectorAll(".group"));
  var buttons = [].slice.call(nav.querySelectorAll("button"));
  var filter = "all";
  nav.hidden = groups.length === 0;
  function apply() {
    var term = box.value.trim().toLowerCase();
    var shown = 0;
    groups.forEach(function (g) {
      var sevOk = filter === "all" || g.dataset.severity === filter;
      var count = 0;
      [].forEach.call(g.querySelectorAll(".finding"), function (row) {
        var ok = sevOk && row.textContent.toLowerCase().indexOf(term) > -1;
        row.hidden = !ok;
        if (ok) count += 1;
      });
      g.hidden = count === 0;
      shown += count;
    });
    none.hidden = shown > 0 || groups.length === 0;
    buttons.forEach(function (b) {
      b.setAttribute("aria-pressed", String(b.dataset.filter === filter));
    });
  }
  buttons.forEach(function (b) {
    b.addEventListener("click", function () { filter = b.dataset.filter; apply(); });
  });
  box.addEventListener("input", apply);
  apply();
})();
"""
