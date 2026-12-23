
function toggleMobileToc() {
  var drawer = document.getElementById("mobile-toc-drawer");
  if (drawer) drawer.classList.toggle("hidden");
}

window.addEventListener("scroll", function () {
  var h = document.documentElement.scrollHeight - document.documentElement.clientHeight;
  var bar = document.getElementById("scroll-progress");
  if (bar && h > 0) bar.style.width = (document.documentElement.scrollTop / h) * 100 + "%";
});

document.addEventListener("DOMContentLoaded", function () {
  var links = document.querySelectorAll(".toc-link");
  var observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      var id = entry.target.getAttribute("id");
      links.forEach(function (link) {
        link.classList.toggle("active", link.getAttribute("href") === "#" + id);
      });
    });
  }, { rootMargin: "-20% 0px -60% 0px" });
  document.querySelectorAll("article section[id]").forEach(function (s) { observer.observe(s); });
  document.querySelectorAll("code[data-original]").forEach(function (el) { el._originalText = el.textContent; });
  if (window.hljs) {
    document.querySelectorAll("pre code").forEach(function (block) { hljs.highlightElement(block); });
  }
  if (typeof simReset === "function") simReset();
});

/* Sandbox Python chạy bằng Pyodide */
var pyodideInstance = null;
async function getPyodide() {
  if (!pyodideInstance && window.loadPyodide) pyodideInstance = await window.loadPyodide();
  return pyodideInstance;
}

async function runPythonCode(editorId, outputId, containerId) {
  var editor = document.getElementById(editorId);
  var output = document.getElementById(outputId);
  var container = document.getElementById(containerId);
  if (!editor || !output) return;
  if (container) container.classList.remove("hidden");
  var code = editor.innerText || editor.textContent;
  var preludeIds = (editor.getAttribute("data-prelude") || "").split(",").filter(Boolean);
  var prelude = preludeIds.map(function (id) {
    var el = document.getElementById("py-prelude-" + id);
    return el ? el.textContent : "";
  }).join("\n");
  output.innerText = "Đang khởi tạo trình thông dịch Python trong trình duyệt...";
  try {
    var pyodide = await getPyodide();
    if (!pyodide) { output.innerText = "Không tải được trình thông dịch Python. Kiểm tra kết nối mạng."; return; }
    var buffer = "";
    pyodide.setStdout({ batched: function (s) { buffer += s + "\n"; } });
    pyodide.setStderr({ batched: function (s) { buffer += "Lỗi: " + s + "\n"; } });
    try {
      await pyodide.runPythonAsync("import sys\nfor _k in [k for k in list(sys.modules['__main__'].__dict__) if not k.startswith('__') and k not in ('sys',)]:\n    del sys.modules['__main__'].__dict__[_k]");
    } catch (e) {}
    if (prelude) await pyodide.runPythonAsync(prelude);
    await pyodide.runPythonAsync(code);
    output.innerText = buffer.trim() || "Chạy xong, không có dòng in ra.";
    showMatch(editorId, buffer.trim());
  } catch (err) {
    output.innerText = "Lỗi khi chạy:\n" + err;
  }
}

function clearSandbox(editorId, outputId, containerId) {
  var editor = document.getElementById(editorId);
  var output = document.getElementById(outputId);
  var container = document.getElementById(containerId);
  if (editor) {
    var orig = editor._originalText || editor.getAttribute("data-original");
    if (orig) {
      editor.textContent = orig;
      editor.removeAttribute("data-highlighted");
      if (window.hljs) hljs.highlightElement(editor);
    }
  }
  if (output) output.innerText = "";
  if (container) container.classList.add("hidden");
}

function copySandboxCode(editorId, btn) {
  var editor = document.getElementById(editorId);
  if (!editor || !navigator.clipboard) return;
  navigator.clipboard.writeText(editor.innerText || editor.textContent).then(function () {
    var old = btn.innerHTML;
    btn.innerHTML = '<i class="ph-bold ph-check text-emerald-600 text-xs"></i> Đã chép';
    setTimeout(function () { btn.innerHTML = old; }, 1500);
  }).catch(function () {});
}

/* Tự kiểm tra */
var SELFTEST_KEYS = __SELFTEST_KEYS__;
function checkSelfTest() {
  var correct = 0;
  var total = Object.keys(SELFTEST_KEYS).length;
  Object.keys(SELFTEST_KEYS).forEach(function (q) {
    var chosen = document.querySelector('input[name="' + q + '"]:checked');
    var fb = document.getElementById("feedback-" + q);
    var ok = chosen && chosen.value === SELFTEST_KEYS[q];
    if (ok) correct++;
    fb.classList.remove("hidden", "bg-emerald-50", "border-emerald-200", "bg-rose-50", "border-rose-200");
    fb.classList.add(ok ? "bg-emerald-50" : "bg-rose-50", ok ? "border-emerald-200" : "border-rose-200");
  });
  var res = document.getElementById("selftest-result");
  res.classList.remove("hidden");
  res.textContent = "Bạn trả lời đúng " + correct + "/" + total + " câu.";
}

/* So khớp kết quả chạy với kết quả mong đợi */
function normOut(t) { return (t || "").replace(/\r/g, "").split("\n").map(function (l) { return l.replace(/\s+$/, ""); }).join("\n").trim(); }
function showMatch(editorId, actual) {
  var n = editorId.replace("code-", "");
  var exp = document.getElementById("expected-" + n);
  var badge = document.getElementById("match-" + n);
  if (!exp || !badge) return;
  var ok = normOut(exp.textContent) === normOut(actual);
  badge.classList.remove("hidden", "text-emerald-700", "text-amber-700");
  badge.classList.add(ok ? "text-emerald-700" : "text-amber-700");
  badge.textContent = ok ? "Khớp với kết quả mong đợi." : "Chưa khớp với kết quả mong đợi. Nếu bạn đã sửa mã, bấm nút khôi phục để chạy lại mã gốc.";
}

/* Thẻ tóm tắt mở hộp thoại chi tiết */
function openModal(id) {
  var d = document.getElementById(id);
  if (!d) return;
  if (typeof d.showModal === "function") d.showModal(); else d.setAttribute("open", "");
  document.body.classList.add("modal-open");
  var body = d.querySelector(".ks-modal-body");
  if (body) body.scrollTop = 0;
}
function closeModal(id) {
  var d = document.getElementById(id);
  if (!d) return;
  if (typeof d.close === "function") d.close(); else d.removeAttribute("open");
  document.body.classList.remove("modal-open");
}
function switchModal(fromId, toId) { closeModal(fromId); openModal(toId); }
document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll("dialog.ks-modal").forEach(function (d) {
    d.addEventListener("close", function () {
      // Sự kiện close đến sau khi thẻ kế tiếp đã mở: chỉ bỏ khóa cuộn khi không còn hộp thoại nào mở.
      if (!document.querySelector("dialog[open]")) document.body.classList.remove("modal-open");
    });
    d.addEventListener("click", function (e) { if (e.target === d) closeModal(d.id); });
  });
});

/* Khung chạy JavaScript: chạy ngay trong trang, gom lại mọi dòng console */
function formatJsValue(v) {
  if (typeof v === "string") return v;
  if (v === undefined) return "undefined";
  if (typeof v === "number" || typeof v === "boolean" || v === null) return String(v);
  return JSON.stringify(v);
}

var JS_LINE_LIMIT = 300;
var JS_TIME_LIMIT_MS = 2000;
var JS_DIALOG_LIMIT = 30;
var JS_LOOP_LIMIT = 100000;
var JS_STOPPED = "Đã dừng: chương trình chạy quá lâu hoặc in quá nhiều dòng. Kiểm tra điều kiện dừng của vòng lặp.";

function runJsCode(editorId, outputId, containerId) {
  var editor = document.getElementById(editorId);
  var output = document.getElementById(outputId);
  var container = document.getElementById(containerId);
  if (!editor || !output) return;
  if (container) container.classList.remove("hidden");
  var code = editor.innerText || editor.textContent;
  var lines = [];
  var done = false;
  var finish = function (errorText) {
    if (done) return;
    done = true;
    if (errorText) lines.push(errorText);
    var text = lines.join("\n");
    output.innerText = text || "Chạy xong, không có dòng in ra.";
    if (!errorText) showMatch(editorId, text);
  };
  // Mã không cần hộp thoại chạy trong Worker: vòng lặp không dừng cũng không làm treo trang.
  if (window.Worker && !/\b(prompt|alert|confirm)\s*\(/.test(code)) {
    var source = formatJsValue.toString() + ";onmessage=function(e){var count=0;function write(){count++;" +
      "if(count>" + JS_LINE_LIMIT + ")throw new RangeError('__LIMIT__');" +
      "postMessage({log:Array.prototype.map.call(arguments,formatJsValue).join(' ')});}" +
      "var c={log:write,info:write,warn:write,error:write,table:write};" +
      "try{new Function('console','\"use strict\";\\n'+e.data)(c);postMessage({end:true});}" +
      "catch(err){postMessage({end:true,name:err.name,message:err.message});}};";
    try {
      var url = URL.createObjectURL(new Blob([source], { type: "text/javascript" }));
      var worker = new Worker(url);
      var timer = setTimeout(function () { worker.terminate(); finish(JS_STOPPED); }, JS_TIME_LIMIT_MS);
      worker.onmessage = function (event) {
        var data = event.data;
        if (!data.end) { lines.push(data.log); return; }
        clearTimeout(timer);
        worker.terminate();
        URL.revokeObjectURL(url);
        if (data.message === "__LIMIT__") finish(JS_STOPPED);
        else finish(data.name ? "Lỗi khi chạy: " + data.name + ": " + data.message : "");
      };
      worker.postMessage(code);
      return;
    } catch (err) { /* trình duyệt không cho tạo Worker: chạy ngay trong trang */ }
  }
  runJsInPage(code, lines, finish);
}

function runJsInPage(code, lines, finish) {
  var ticks = 0;
  var dialogs = 0;
  var tick = function () {
    ticks++;
    if (ticks > JS_LOOP_LIMIT) throw new RangeError("__LIMIT__");
  };
  var write = function () {
    if (lines.length >= JS_LINE_LIMIT) throw new RangeError("__LIMIT__");
    lines.push(Array.prototype.map.call(arguments, formatJsValue).join(" "));
  };
  var countDialog = function () {
    dialogs++;
    if (dialogs > JS_DIALOG_LIMIT) throw new RangeError("__LIMIT__");
  };
  var pageConsole = { log: write, info: write, warn: write, error: write, table: write };
  var guardedPrompt = function (message, value) { countDialog(); return window.prompt(message, value); };
  var guardedAlert = function (message) { countDialog(); window.alert(message); };
  var guarded = code
    .replace(/\b(for|while)\s*\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)\s*\{/g, "$& __tick();")
    .replace(/\bdo\s*\{/g, "$& __tick();");
  try {
    new Function("console", "prompt", "alert", "__tick", '"use strict";\n' + guarded)(pageConsole, guardedPrompt, guardedAlert, tick);
    finish("");
  } catch (err) {
    finish(err.message === "__LIMIT__" ? JS_STOPPED : "Lỗi khi chạy: " + err.name + ": " + err.message);
  }
}
