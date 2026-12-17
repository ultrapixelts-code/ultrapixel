(function () {
  var f = document.getElementById("ppwr-form");
  if (!f) return;
  var input = document.getElementById("ppwr-file"), msg = document.getElementById("ppwr-msg"), btn = f.querySelector("button");
  var d = f.dataset, ENDPOINT = "https://ultrapixel-ppwr-portale." + "onrender.com/genera";
  function say(t) { msg.textContent = t; msg.hidden = false; }
  function filename(r) {
    var m = (r.headers.get("Content-Disposition") || "").match(/filename\*?=(?:UTF-8\'\')?"?([^";]+)/i);
    return m ? decodeURIComponent(m[1]) : "PPWR.pdf";
  }
  f.addEventListener("submit", function (ev) {
    ev.preventDefault();
    var file = input.files && input.files[0];
    if (!file) { say(d.nofile); return; }
    if (file.size > 10 * 1024 * 1024) { say(d.big); return; }
    var fd = new FormData(); fd.append("scheda", file); fd.append("lang", d.lang);
    btn.disabled = true; say(d.busy);
    fetch(ENDPOINT, { method: "POST", body: fd, headers: { Accept: "application/json" } })
      .then(function (r) {
        if (!r.ok) { return r.json().then(function (j) { say(j.error && j.error.message ? j.error.message : d.conn); }, function () { say(d.conn); }); }
        return r.blob().then(function (b) {
          var u = URL.createObjectURL(b), a = document.createElement("a");
          a.href = u; a.download = filename(r); document.body.appendChild(a); a.click(); a.remove(); URL.revokeObjectURL(u);
          say(d.ok);
        });
      })
      .catch(function () { say(d.conn); })
      .then(function () { btn.disabled = false; });
  });
})();
