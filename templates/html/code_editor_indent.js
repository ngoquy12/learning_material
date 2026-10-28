(function () {
  "use strict";

  var TWO_SPACE_LANGS = /^(javascript|js|jsx|typescript|ts|tsx|html|xml|css|json|yaml|yml)$/;

  function unitFor(languageName) {
    return TWO_SPACE_LANGS.test(languageName || "") ? "  " : "    ";
  }

  function languageOf(el) {
    var match = (el.className || "").match(/language-([\w+-]+)/);
    return match ? match[1] : "";
  }

  function lineStart(text, index) {
    return text.lastIndexOf("\n", index - 1) + 1;
  }

  function leadingSpace(line) {
    return line.match(/^[ \t]*/)[0];
  }

  // Tab / Shift+Tab. Khong chon gi: chen den moi cot ke tiep cua don vi thut le.
  // Chon nhieu dong hoac Shift: thut vao / lui ra tung dong.
  function applyTab(text, start, end, shift, unit) {
    var multiLine = text.slice(start, end).indexOf("\n") !== -1;
    if (!shift && start === end) {
      var column = start - lineStart(text, start);
      var pad = unit.length - (column % unit.length);
      var spaces = new Array(pad + 1).join(" ");
      return { text: text.slice(0, start) + spaces + text.slice(end), start: start + pad, end: start + pad };
    }
    if (!shift && !multiLine && start !== end) {
      return { text: text.slice(0, start) + unit + text.slice(end), start: start + unit.length, end: start + unit.length };
    }
    var from = lineStart(text, start);
    var tail = end > start && text.charAt(end - 1) === "\n" ? end - 1 : end;
    var lineEnd = text.indexOf("\n", tail);
    if (lineEnd === -1) lineEnd = text.length;
    var lines = text.slice(from, lineEnd).split("\n");
    var firstDelta = 0;
    var totalDelta = 0;
    var changed = lines.map(function (line, i) {
      var delta;
      var out;
      if (shift) {
        var lead = leadingSpace(line);
        var cut = lead.charAt(0) === "\t" ? 1 : Math.min(unit.length, lead.length);
        out = line.slice(cut);
        delta = -cut;
      } else {
        out = line.length ? unit + line : line;
        delta = line.length ? unit.length : 0;
      }
      if (i === 0) firstDelta = delta;
      totalDelta += delta;
      return out;
    });
    var newStart = Math.max(from, start + firstDelta);
    return {
      text: text.slice(0, from) + changed.join("\n") + text.slice(lineEnd),
      start: newStart,
      end: Math.max(newStart, end + totalDelta)
    };
  }

  // Enter giu thut le cua dong hien tai, them 1 cap sau dau mo khoi.
  function applyEnter(text, start, end, unit, languageName) {
    var before = text.slice(0, start);
    var currentLine = before.slice(lineStart(before, before.length));
    var indent = leadingSpace(currentLine);
    var trimmed = before.replace(/[ \t]+$/, "");
    var last = trimmed.charAt(trimmed.length - 1);
    var isPython = languageName === "python" || languageName === "py";
    var opensBlock = /[(\[{]/.test(last) || (isPython && last === ":");
    var inner = opensBlock ? indent + unit : indent;
    var after = text.slice(end);
    var closing = opensBlock && /^[ \t]*[)\]}]/.test(after);
    var insert = "\n" + inner + (closing ? "\n" + indent : "");
    var caret = start + 1 + inner.length;
    return { text: before + insert + after, start: caret, end: caret };
  }

  // Backspace tren vung toan dau cach: lui ve moc thut le ke truoc.
  function applyBackspace(text, start, end, unit) {
    if (start !== end) return null;
    var from = lineStart(text, start);
    var prefix = text.slice(from, start);
    if (!prefix.length || /[^ ]/.test(prefix)) return null;
    var back = prefix.length % unit.length || unit.length;
    return { text: text.slice(0, start - back) + text.slice(end), start: start - back, end: start - back };
  }

  function caretOffset(el, node, offset) {
    var range = document.createRange();
    range.selectNodeContents(el);
    range.setEnd(node, offset);
    return range.toString().length;
  }

  function selectionOffsets(el) {
    var sel = window.getSelection();
    if (!sel || !sel.rangeCount) return null;
    var range = sel.getRangeAt(0);
    if (!el.contains(range.startContainer) || !el.contains(range.endContainer)) return null;
    return {
      start: caretOffset(el, range.startContainer, range.startOffset),
      end: caretOffset(el, range.endContainer, range.endOffset)
    };
  }

  function placeCaret(el, start, end) {
    var walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    var seen = 0;
    var startPos = null;
    var endPos = null;
    var node;
    while ((node = walker.nextNode())) {
      var len = node.nodeValue.length;
      if (!startPos && start <= seen + len) startPos = [node, start - seen];
      if (!endPos && end <= seen + len) endPos = [node, end - seen];
      seen += len;
      if (startPos && endPos) break;
    }
    if (!startPos) startPos = [el, el.childNodes.length];
    if (!endPos) endPos = startPos;
    var range = document.createRange();
    range.setStart(startPos[0], startPos[1]);
    range.setEnd(endPos[0], endPos[1]);
    var sel = window.getSelection();
    sel.removeAllRanges();
    sel.addRange(range);
  }

  function commit(el, result) {
    el.textContent = result.text;
    if (window.hljs && window.hljs.highlightElement) {
      try {
        delete el.dataset.highlighted;
        window.hljs.highlightElement(el);
      } catch (err) { /* khong co highlight van dung duoc */ }
    }
    placeCaret(el, result.start, result.end);
    el.dispatchEvent(new Event("input", { bubbles: true }));
  }

  function attach(el) {
    if (el._indentAttached) return;
    el._indentAttached = true;
    var languageName = languageOf(el);
    var unit = unitFor(languageName);
    el.addEventListener("keydown", function (event) {
      if (event.isComposing || event.ctrlKey || event.metaKey || event.altKey) return;
      if (event.key === "Escape") { el._leaveWithTab = true; return; }
      var offsets = selectionOffsets(el);
      if (!offsets) return;
      var text = el.textContent;
      var result = null;
      if (event.key === "Tab") {
        if (el._leaveWithTab) { el._leaveWithTab = false; return; }
        result = applyTab(text, offsets.start, offsets.end, event.shiftKey, unit);
      } else if (event.key === "Enter" && !event.shiftKey) {
        result = applyEnter(text, offsets.start, offsets.end, unit, languageName);
      } else if (event.key === "Backspace") {
        result = applyBackspace(text, offsets.start, offsets.end, unit);
      }
      if (!result) return;
      event.preventDefault();
      commit(el, result);
    });
    el.addEventListener("paste", function (event) {
      var data = event.clipboardData && event.clipboardData.getData("text/plain");
      if (data === undefined || data === null) return;
      var offsets = selectionOffsets(el);
      if (!offsets) return;
      event.preventDefault();
      var text = el.textContent;
      var pasted = data.replace(/\r\n?/g, "\n").replace(/\t/g, unit);
      var caret = offsets.start + pasted.length;
      commit(el, { text: text.slice(0, offsets.start) + pasted + text.slice(offsets.end), start: caret, end: caret });
    });
  }

  function attachAll() {
    var nodes = document.querySelectorAll('code[contenteditable="true"]');
    for (var i = 0; i < nodes.length; i++) attach(nodes[i]);
  }

  var api = { unitFor: unitFor, applyTab: applyTab, applyEnter: applyEnter, applyBackspace: applyBackspace, attach: attach, attachAll: attachAll };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (typeof document !== "undefined") {
    window.CodeEditorIndent = api;
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", attachAll);
    else attachAll();
  }
})();
