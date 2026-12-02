/* FTT Lessons: quiz engine, mock test, progress, page helpers.
   Progress lives in localStorage under one key; every access is guarded,
   so the site still works (without memory) in private windows. */
(function () {
  "use strict";
  var KEY = "ftt-lessons-v1";
  var MOCK_KEY = "ftt-lessons-mock-v1";
  var QB = window.QBANK || {};
  var LS = window.LESSONS || {};

  function load() {
    try { return JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (e) { return {}; }
  }
  function save(st) {
    try { localStorage.setItem(KEY, JSON.stringify(st)); } catch (e) { /* ignore */ }
  }
  var state = load();
  function rec(id) { return state[id] || { n: 0, miss: 0, last: "" }; }
  function record(id, ok) {
    var r = rec(id);
    r.n += 1;
    if (!ok) r.miss += 1;
    r.last = ok ? "ok" : "bad";
    state[id] = r;
    save(state);
  }
  function lessonIds(num) {
    return Object.keys(QB).filter(function (id) { return QB[id].lesson === num; });
  }
  function lessonProgress(num) {
    var ids = lessonIds(num), ok = 0, seen = 0;
    ids.forEach(function (id) { var r = state[id]; if (r) { seen++; if (r.last === "ok") ok++; } });
    return { total: ids.length, ok: ok, seen: seen };
  }

  /* ------------------------------------------------------------ quiz */
  var LETTERS = "ABCDEFG";

  function Quiz(el, ids, opts) {
    this.el = el;
    this.ids = ids.filter(function (id) { return QB[id]; });
    this.kind = opts.kind || "quiz";
    this.title = opts.title || "Quick check";
    this.i = 0;
    this.results = [];
    this.render();
  }
  Quiz.prototype.render = function () {
    var self = this;
    if (!this.ids.length) { this.el.innerHTML = '<p class="muted">No questions here yet.</p>'; return; }
    if (this.i >= this.ids.length) { return this.renderScore(); }
    var q = QB[this.ids[this.i]], r = rec(q.id);
    var kindLabel = (this.kind === "test" ? "◎ " : "⚡ ") + this.title + " · " + (this.i + 1) + " of " + this.ids.length;
    var html = '<div class="qc"><div class="qc-head"><span class="qc-kind">' + esc(kindLabel) + "</span>";
    if (q.level) html += '<span class="pill">' + q.level + "</span>";
    if (q.weak) html += '<span class="pill weak">⚑ Weak spot</span>';
    if (r.miss > 0) html += '<span class="pill warn">↻ Missed ' + r.miss + "× before</span>";
    else if (r.last === "ok") html += '<span class="pill ok">✓ Got it before</span>';
    if (this.ids.length > 1) {
      html += '<span class="qc-dots">';
      for (var k = 0; k < this.ids.length; k++) {
        var c = k === this.i ? "cur" : (this.results[k] === true ? "g" : (this.results[k] === false ? "b" : ""));
        html += '<span class="' + c + '"></span>';
      }
      html += "</span>";
    }
    html += '</div><div class="qc-q">' + q.q + "</div>";
    if (q.fig) html += '<div class="qc-fig">' + q.fig + "</div>";
    html += '<div class="qc-opts">';
    q.opts.forEach(function (o, k) {
      html += '<button type="button" class="opt" data-k="' + k + '"><span class="lt">' + LETTERS[k] + '</span><span class="txt">' + o.t + "</span></button>";
    });
    html += '</div><div class="qc-foot"><button type="button" class="qc-btn" disabled>Check</button>';
    if (q.hint) html += '<button type="button" class="qc-hint-btn">💡 Hint</button>';
    html += '</div><div class="qc-hint" hidden>' + (q.hint || "") + '</div><div class="qc-fb"></div></div>';
    this.el.innerHTML = html;

    var chosen = null, checked = false;
    var btns = this.el.querySelectorAll(".opt");
    var go = this.el.querySelector(".qc-btn");
    btns.forEach(function (b) {
      b.addEventListener("click", function () {
        if (checked) return;
        btns.forEach(function (x) { x.classList.remove("sel"); });
        b.classList.add("sel");
        chosen = +b.getAttribute("data-k");
        go.disabled = false;
      });
    });
    var hb = this.el.querySelector(".qc-hint-btn");
    if (hb) hb.addEventListener("click", function () {
      var h = self.el.querySelector(".qc-hint"); h.hidden = !h.hidden;
    });
    go.addEventListener("click", function () {
      if (!checked) {
        if (chosen === null) return;
        checked = true;
        var ok = !!q.opts[chosen].ok;
        btns.forEach(function (b, k) {
          b.disabled = true;
          b.classList.remove("sel");
          var o = q.opts[k];
          if (o.ok) b.classList.add("right");
          else if (k === chosen) b.classList.add("wrong");
          else b.classList.add("dim");
          if (o.why) {
            var w = document.createElement("span"); w.className = "why"; w.innerHTML = o.why; b.appendChild(w);
          }
        });
        record(q.id, ok);
        self.results[self.i] = ok;
        var dot = self.el.querySelectorAll(".qc-dots span")[self.i];
        if (dot) dot.className = ok ? "g" : "b";
        var fb = self.el.querySelector(".qc-fb");
        fb.className = "qc-fb " + (ok ? "good" : "bad");
        fb.textContent = ok ? "Correct." : "Not quite. The right answer is " + LETTERS[q.opts.findIndex(function (o) { return o.ok; })] + "; read why each option is right or wrong.";
        go.textContent = self.i + 1 < self.ids.length ? "Next →" : (self.ids.length > 1 ? "See score" : "Done");
        if (self.i + 1 >= self.ids.length && self.ids.length === 1) go.disabled = true;
        refreshProgress();
      } else {
        self.i += 1;
        self.render();
        self.el.scrollIntoView({ block: "nearest", behavior: "smooth" });
      }
    });
  };
  Quiz.prototype.renderScore = function () {
    var self = this;
    var got = this.results.filter(function (x) { return x === true; }).length;
    var missed = this.ids.filter(function (id, k) { return self.results[k] === false; });
    var html = '<div class="qc"><div class="qc-head"><span class="qc-kind">' + esc(this.title) + ' · done</span></div><div class="qc-score">';
    html += '<div class="big">' + got + " / " + this.ids.length + "</div>";
    html += "<div>" + (got === this.ids.length ? "Perfect. Move on." : (got / this.ids.length >= 0.7 ? "Good. Reread the blocks behind the misses." : "Reread this part of the lesson, then retry.")) + "</div>";
    if (missed.length) {
      html += "<ul>";
      missed.forEach(function (id) { html += "<li>" + QB[id].q + "</li>"; });
      html += "</ul>";
    }
    html += '<div class="row"><button type="button" class="btn ghost" data-a="all">Retry all</button>';
    if (missed.length) html += '<button type="button" class="btn" data-a="missed">Retry the ' + missed.length + " missed</button>";
    html += "</div></div></div>";
    this.el.innerHTML = html;
    this.el.querySelectorAll("button[data-a]").forEach(function (b) {
      b.addEventListener("click", function () {
        if (b.getAttribute("data-a") === "missed") self.ids = missed;
        self.i = 0; self.results = []; self.render();
      });
    });
  };

  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }

  document.querySelectorAll(".quiz").forEach(function (el) {
    var ids = (el.getAttribute("data-ids") || "").split(",").filter(Boolean);
    new Quiz(el, ids, { kind: el.getAttribute("data-kind"), title: el.getAttribute("data-title") });
  });

  /* ------------------------------------------------------------ progress displays */
  function refreshProgress() {
    document.querySelectorAll(".lcard[data-lesson]").forEach(function (c) {
      var p = lessonProgress(+c.getAttribute("data-lesson"));
      var pct = p.total ? Math.round(100 * p.ok / p.total) : 0;
      var bar = c.querySelector(".lc-bar span"); if (bar) bar.style.width = pct + "%";
      var t = c.querySelector(".lc-prog");
      if (t) t.textContent = p.seen ? (p.ok + " of " + p.total + " right on last try") : "Not started";
    });
    document.querySelectorAll(".toc-prog[data-lesson]").forEach(function (t) {
      var p = lessonProgress(+t.getAttribute("data-lesson"));
      t.textContent = p.total ? ("Progress: " + p.ok + " / " + p.total + " questions right") : "";
    });
  }
  refreshProgress();

  /* ------------------------------------------------------------ deep links */
  // a link into a collapsed panel opens it
  function openTarget() {
    if (!location.hash) return;
    var t = document.getElementById(location.hash.slice(1));
    if (!t) return;
    var d = t.closest("details"); if (d) d.open = true;
    return t;
  }
  window.addEventListener("hashchange", openTarget);
  var first = openTarget();
  if (first) {
    // quizzes render after the browser's own jump, so jump again once layout settles
    var jump = function () { first.scrollIntoView({ block: "start" }); };
    requestAnimationFrame(jump);
    window.addEventListener("load", function () { setTimeout(jump, 30); });
  }

  /* ------------------------------------------------------------ toc */
  var toc = document.querySelector(".toc");
  if (toc) {
    toc.addEventListener("click", function (e) {
      if (window.innerWidth <= 920 && (e.target === toc)) toc.classList.toggle("open");
    });
    var links = Array.prototype.slice.call(toc.querySelectorAll("a[href^='#']"));
    var targets = links.map(function (l) { return document.getElementById(l.getAttribute("href").slice(1)); });
    function onScroll() {
      var y = window.scrollY + 150, cur = -1;
      targets.forEach(function (t, k) { if (t && t.getBoundingClientRect().top + window.scrollY <= y) cur = k; });
      links.forEach(function (l, k) { l.classList.toggle("on", k === cur); });
    }
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("load", function () { setTimeout(onScroll, 50); });
    window.addEventListener("hashchange", function () { setTimeout(onScroll, 400); });
    onScroll();
  }

  /* ------------------------------------------------------------ review page */
  var go = document.getElementById("rv-go");
  if (go) {
    var area = document.getElementById("rv-area");
    var stats = document.getElementById("rv-stats");
    function pool() {
      var L = document.getElementById("rv-lesson").value;
      var ids = Object.keys(QB).filter(function (id) { return L === "all" || QB[id].lesson === +L; });
      return ids;
    }
    function showStats() {
      var ids = Object.keys(QB), seen = 0, ok = 0, missed = 0;
      ids.forEach(function (id) { var r = state[id]; if (r) { seen++; if (r.last === "ok") ok++; if (r.miss > 0 && r.last !== "ok") missed++; } });
      stats.textContent = ids.length + " questions in all · " + seen + " answered · " + ok + " right on last try · " + missed + " still missed.";
    }
    function shuffle(a) { for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)); var t = a[i]; a[i] = a[j]; a[j] = t; } return a; }
    go.addEventListener("click", function () {
      var mode = document.getElementById("rv-mode").value, ids = pool();
      if (mode === "missed") ids = ids.filter(function (id) { var r = state[id]; return r && r.miss > 0 && r.last !== "ok"; });
      if (mode === "unseen") ids = ids.filter(function (id) { return !state[id]; });
      if (mode === "weak") ids = ids.filter(function (id) { return QB[id].weak; });
      ids = shuffle(ids);
      if (mode === "random") ids = ids.slice(0, 20);
      if (!ids.length) {
        area.innerHTML = '<div class="box note"><div class="box-label">ℹ NOTHING TO DRILL</div><p>' +
          (mode === "missed" ? "No missed questions in this set. Try “Random 20”." : "No questions match.") + "</p></div>";
        return;
      }
      area.innerHTML = '<div class="quiz"></div>';
      new Quiz(area.firstChild, ids, { kind: "test", title: mode === "missed" ? "Missed questions" : (mode === "weak" ? "My weak spots" : "Review") });
      showStats();
    });
    document.getElementById("rv-reset").addEventListener("click", function () {
      if (!confirm("Clear every saved answer in this browser?")) return;
      state = {}; save(state); showStats(); area.innerHTML = "";
    });
    showStats();
  }
  /* ------------------------------------------------------------ mock test */
  var mk = document.getElementById("mock");
  if (mk) {
    var N = +mk.getAttribute("data-n"), MIN = +mk.getAttribute("data-min"), PASS = +mk.getAttribute("data-pass");
    var M = null, tick = null;
    function hist() { try { return JSON.parse(localStorage.getItem(MOCK_KEY) || "[]") || []; } catch (e) { return []; } }
    function saveHist(h) { try { localStorage.setItem(MOCK_KEY, JSON.stringify(h.slice(-20))); } catch (e) { /* ignore */ } }
    function shuf(a) { for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)); var t = a[i]; a[i] = a[j]; a[j] = t; } return a; }
    // drop later questions whose wording repeats an earlier one (a few facts are asked in two lessons)
    function uniq(ids) {
      var seen = {};
      return ids.filter(function (id) {
        var k = String(QB[id].q).toLowerCase().replace(/[^a-z0-9]+/g, " ");
        if (seen[k]) return false; seen[k] = 1; return true;
      });
    }
    function pick(mode) {
      var all = uniq(shuf(Object.keys(QB)));
      if (mode === "weak") {
        // half from questions missed before or flagged, the rest random
        var hard = shuf(all.filter(function (id) { var r = state[id]; return QB[id].weak || (r && r.miss > 0 && r.last !== "ok"); })).slice(0, Math.floor(N / 2));
        var rest = shuf(all.filter(function (id) { return hard.indexOf(id) < 0; })).slice(0, N - hard.length);
        return shuf(hard.concat(rest));
      }
      // spread across lessons: take questions round-robin from each lesson's shuffled pile
      var piles = {}, out = [];
      all.forEach(function (id) { (piles[QB[id].lesson] = piles[QB[id].lesson] || []).push(id); });
      var keys = Object.keys(piles); keys.forEach(function (k) { shuf(piles[k]); });
      while (out.length < N && keys.some(function (k) { return piles[k].length; })) {
        shuf(keys).forEach(function (k) { if (out.length < N && piles[k].length) out.push(piles[k].pop()); });
      }
      return shuf(out);
    }
    function fmt(sec) { var m = Math.floor(sec / 60), s2 = sec % 60; return m + ":" + (s2 < 10 ? "0" : "") + s2; }
    function intro() {
      var h = hist(), total = Object.keys(QB).length;
      var html = '<div class="qc mk-intro"><div class="qc-head"><span class="qc-kind">◎ Mock Final Theory Test</span></div>';
      html += "<p><b>" + Math.min(N, total) + " questions · " + MIN + " minutes · pass at " + PASS + ".</b> You can move between questions, change answers and flag ones to come back to. Nothing is marked until you press Finish (or the time runs out).</p>";
      html += '<div class="row"><button type="button" class="btn" data-m="mixed">Start a mixed test</button><button type="button" class="btn ghost" data-m="weak">Start a test weighted to my weak spots</button></div>';
      if (h.length) {
        html += '<div class="mk-hist"><b>Past attempts:</b> ' + h.slice().reverse().map(function (x) {
          return x.d + " · " + x.s + "/" + x.n + (x.s >= x.p ? " ✓" : " ✗");
        }).join(" &nbsp;|&nbsp; ") + "</div>";
      }
      html += "</div>";
      mk.innerHTML = html;
      mk.querySelectorAll("button[data-m]").forEach(function (b) { b.addEventListener("click", function () { start(b.getAttribute("data-m")); }); });
    }
    function start(mode) {
      var ids = pick(mode);
      M = { ids: ids, ans: ids.map(function () { return null; }), flag: ids.map(function () { return false; }), i: 0, left: MIN * 60, done: false };
      clearInterval(tick);
      tick = setInterval(function () {
        if (!M || M.done) return;
        M.left -= 1;
        var t = mk.querySelector(".mk-time");
        if (t) { t.textContent = "⏱ " + fmt(Math.max(0, M.left)); t.classList.toggle("low", M.left <= 300); }
        if (M.left <= 0) finish(true);
      }, 1000);
      draw();
      mk.scrollIntoView({ block: "start" });
    }
    function navHtml() {
      var h = '<div class="mk-nav">';
      M.ids.forEach(function (id, k) {
        var c = [];
        if (M.done) c.push(M.ans[k] !== null && QB[id].opts[M.ans[k]].ok ? "ok" : "bad");
        else { if (M.ans[k] !== null) c.push("done"); if (M.flag[k]) c.push("flag"); }
        if (k === M.i) c.push("cur");
        h += '<button type="button" data-k="' + k + '" class="' + c.join(" ") + '">' + (k + 1) + "</button>";
      });
      return h + "</div>";
    }
    function draw() {
      var q = QB[M.ids[M.i]], answered = M.ans.filter(function (a) { return a !== null; }).length;
      var html = '<div class="mk-bar"><span class="mk-time' + (M.left <= 300 ? " low" : "") + '">⏱ ' + fmt(Math.max(0, M.left)) + "</span><span>" + answered + " / " + M.ids.length + ' answered</span><span class="sp"></span><button type="button" class="btn small" id="mk-finish">Finish test</button></div>';
      html += '<div class="qc"><div class="qc-head"><span class="qc-kind">Question ' + (M.i + 1) + " of " + M.ids.length + "</span>" + (M.flag[M.i] ? '<span class="pill warn">⚑ Flagged</span>' : "") + "</div>";
      html += '<div class="qc-q">' + q.q + "</div>";
      if (q.fig) html += '<div class="qc-fig">' + q.fig + "</div>";
      html += '<div class="qc-opts">';
      q.opts.forEach(function (o, k) {
        html += '<button type="button" class="opt' + (M.ans[M.i] === k ? " sel" : "") + '" data-k="' + k + '"><span class="lt">' + LETTERS[k] + '</span><span class="txt">' + o.t + "</span></button>";
      });
      html += '</div><div class="mk-foot"><button type="button" class="btn ghost small" id="mk-prev"' + (M.i === 0 ? " disabled" : "") + '>← Back</button><button type="button" class="btn ghost small" id="mk-flag">' + (M.flag[M.i] ? "Unflag" : "⚑ Flag") + '</button><span class="sp"></span><button type="button" class="btn small" id="mk-next">' + (M.i + 1 < M.ids.length ? "Next →" : "Review answers") + "</button></div></div>";
      html += navHtml();
      mk.innerHTML = html;
      mk.querySelectorAll(".opt").forEach(function (b) {
        b.addEventListener("click", function () { M.ans[M.i] = +b.getAttribute("data-k"); draw(); });
      });
      mk.querySelectorAll(".mk-nav button").forEach(function (b) {
        b.addEventListener("click", function () { M.i = +b.getAttribute("data-k"); draw(); });
      });
      document.getElementById("mk-prev").addEventListener("click", function () { if (M.i > 0) { M.i -= 1; draw(); } });
      document.getElementById("mk-next").addEventListener("click", function () {
        if (M.i + 1 < M.ids.length) { M.i += 1; draw(); }
        else { var firstOpen = M.ans.indexOf(null); if (firstOpen >= 0) { M.i = firstOpen; draw(); } else finish(false); }
      });
      document.getElementById("mk-flag").addEventListener("click", function () { M.flag[M.i] = !M.flag[M.i]; draw(); });
      document.getElementById("mk-finish").addEventListener("click", function () { finish(false); });
    }
    function finish(timeUp) {
      if (!M || M.done) return;
      if (!timeUp) {
        var open = M.ans.filter(function (a) { return a === null; }).length;
        if (!confirm(open ? open + " question(s) are unanswered and will count as wrong. Finish the test?" : "Finish the test and see your score?")) return;
      }
      M.done = true; clearInterval(tick);
      var score = 0, byL = {};
      M.ids.forEach(function (id, k) {
        var q = QB[id], ok = M.ans[k] !== null && !!q.opts[M.ans[k]].ok;
        if (ok) score++;
        if (M.ans[k] !== null) record(id, ok);
        var b = byL[q.lesson] = byL[q.lesson] || { n: 0, ok: 0 };
        b.n++; if (ok) b.ok++;
      });
      var h = hist(); var d = new Date();
      h.push({ d: d.getDate() + "/" + (d.getMonth() + 1) + " " + d.getHours() + ":" + (d.getMinutes() < 10 ? "0" : "") + d.getMinutes(), s: score, n: M.ids.length, p: PASS });
      saveHist(h);
      var pass = score >= PASS;
      var html = '<div class="qc mk-result"><div class="qc-head"><span class="qc-kind">◎ Mock test result' + (timeUp ? " · time up" : "") + "</span></div>";
      html += '<div class="mk-score">' + score + " / " + M.ids.length + '</div><div class="mk-verdict ' + (pass ? "pass" : "fail") + '">' + (pass ? "PASS" : "NOT YET") + "</div>";
      html += "<p>" + (pass ? "At or above the pass mark of " + PASS + ". Do it again on another day to make sure it was not luck." : "The pass mark is " + PASS + ". You were " + (PASS - score) + " short. Go through the misses below, then redo the weakest lessons.") + " Time used: " + fmt(MIN * 60 - Math.max(0, M.left)) + ".</p>";
      html += '<div class="tablewrap mk-topics"><table><thead><tr><th>Lesson</th><th>Right</th><th></th></tr></thead><tbody>';
      Object.keys(byL).sort(function (a, b) { return a - b; }).forEach(function (L) {
        var b = byL[L], m = LS[L] || { short: "?", file: "#", code: "" };
        html += '<tr><td><a href="' + m.file + '">' + esc(m.code + " " + m.short) + "</a></td><td>" + b.ok + " / " + b.n + "</td><td>" + (b.ok === b.n ? "✓" : "revise") + "</td></tr>";
      });
      html += '</tbody></table></div><div class="row"><button type="button" class="btn" id="mk-again">New mock test</button></div></div>';
      html += "<h3>Your answers</h3>" + navHtml() + '<div id="mk-rev"></div>';
      mk.innerHTML = html;
      document.getElementById("mk-again").addEventListener("click", intro);
      function showRev(k) {
        M.i = k;
        var q = QB[M.ids[k]], a = M.ans[k], out = '<div class="qc"><div class="qc-head"><span class="qc-kind">Question ' + (k + 1) + "</span>" + (q.level ? '<span class="pill">' + q.level + "</span>" : "") + "</div>";
        out += '<div class="qc-q">' + q.q + "</div>";
        if (q.fig) out += '<div class="qc-fig">' + q.fig + "</div>";
        out += '<div class="qc-opts">';
        q.opts.forEach(function (o, j) {
          var c = o.ok ? "right" : (j === a ? "wrong" : "dim");
          out += '<button type="button" disabled class="opt ' + c + '"><span class="lt">' + LETTERS[j] + '</span><span class="txt">' + o.t + '</span><span class="why">' + o.why + "</span></button>";
        });
        out += "</div>" + (a === null ? '<div class="qc-fb bad">Not answered.</div>' : "") + "</div>";
        document.getElementById("mk-rev").innerHTML = out;
        mk.querySelectorAll(".mk-nav button").forEach(function (b) { b.classList.toggle("cur", +b.getAttribute("data-k") === k); });
      }
      mk.querySelectorAll(".mk-nav button").forEach(function (b) {
        b.addEventListener("click", function () { showRev(+b.getAttribute("data-k")); document.getElementById("mk-rev").scrollIntoView({ block: "nearest", behavior: "smooth" }); });
      });
      var firstBad = -1;
      M.ids.forEach(function (id, k) { if (firstBad < 0 && !(M.ans[k] !== null && QB[id].opts[M.ans[k]].ok)) firstBad = k; });
      showRev(firstBad < 0 ? 0 : firstBad);
      refreshProgress();
      mk.scrollIntoView({ block: "start" });
    }
    window.addEventListener("beforeunload", function (e) { if (M && !M.done) { e.preventDefault(); e.returnValue = ""; } });
    intro();
  }
})();
