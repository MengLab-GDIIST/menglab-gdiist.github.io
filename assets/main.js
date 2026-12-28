const chinese = document.documentElement.lang === 'zh-CN';
const ui = (en, zh) => chinese ? zh : en;

(() => {
  const root = document.documentElement;
  const theme = document.querySelector('.theme-toggle');
  const picker = document.querySelector('.tide-picker');
  const choices = document.querySelector('#tide-options');
  const names = Object.fromEntries(Array.from(choices.children, button =>
    [button.dataset.mode, button.firstChild.textContent.trim()]));
  const themeLabel = theme.getAttribute('aria-label');
  let mode = readTide();
  let timer;
  function syncTheme() {
    clearTimeout(timer);
    applyTide(mode);
    const label = (mode === 'auto' ? names.auto + ' · ' : '') + names[root.dataset.theme];
    theme.title = label;
    theme.setAttribute('aria-label', themeLabel + ui(': ', '：') + label);
    document.querySelector('meta[name="theme-color"]').content = getComputedStyle(root).getPropertyValue('--bg').trim();
    for (const option of choices.children) {
      option.setAttribute('aria-pressed', String(option.dataset.mode === mode));
    }
    if (mode === 'auto') {
      const now = new Date();
      timer = setTimeout(syncTheme, 60000 - now.getSeconds() * 1000 - now.getMilliseconds());
    }
  }
  function showChoices(open) {
    choices.hidden = !open;
    theme.setAttribute('aria-expanded', String(open));
  }
  theme.addEventListener('click', () => {
    closeMenu();
    showChoices(choices.hidden);
  });
  choices.addEventListener('click', event => {
    const option = event.target.closest('button');
    if (!option) return;
    mode = option.dataset.mode;
    try { localStorage.setItem(tideKey, mode); } catch {}
    syncTheme();
    showChoices(false);
    theme.focus();
  });
  for (const type of ['click', 'focusin']) {
    document.addEventListener(type, event => {
      if (!picker.contains(event.target)) showChoices(false);
    });
  }
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !choices.hidden) {
      showChoices(false);
      theme.focus();
    }
  });
  window.addEventListener('storage', event => {
    if (event.key === tideKey || event.key === null) {
      mode = readTide();
      syncTheme();
    }
  });
  window.addEventListener('pageshow', event => {
    if (event.persisted) mode = readTide();
    syncTheme();
  });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) syncTheme(); });
  syncTheme();
  const menu = document.querySelector('.menu-toggle');
  const nav = document.querySelector('#navigation');
  const closeMenu = () => { menu.setAttribute('aria-expanded', 'false'); nav.classList.remove('open'); };
  menu.addEventListener('click', () => {
    const open = menu.getAttribute('aria-expanded') !== 'true';
    menu.setAttribute('aria-expanded', String(open));
    nav.classList.toggle('open', open);
  });
  document.addEventListener('keydown', event => { if (event.key === 'Escape') closeMenu(); });
  document.querySelectorAll('.authors-toggle').forEach(button => {
    const remainder = button.nextElementSibling;
    button.addEventListener('click', () => {
      button.hidden = true;
      button.setAttribute('aria-expanded', 'true');
      remainder.hidden = false;
    });
  });
})();

// Use the calendar in Beijing regardless of the visitor's time zone.
function contactSchedule(subject, message, now = new Date()) {
  const urgent = /紧急|加急|急需|尽快回复|截止日期|即将截止|今天截止|明天截止|面试安排|\b(?:urgent(?:ly)?|asap|time[- ]sensitive|deadline|interview schedule|immediate response|due (?:today|tomorrow))\b/i;
  const text = [subject, message].map(value => value
    .replace(/(?:不|无需|并不)紧急|不用加急|\b(?:not\s+(?:an?\s+)?|non[- ]?|no\s+)urgent\b/gi, ' '));
  const keyword = text[0].match(urgent)?.[0] || text[1].match(urgent)?.[0];
  const date = new Date(now.getTime() + 8 * 3600000);
  const untilMonday = (8 - date.getUTCDay()) % 7;
  const days = keyword ? 1 : untilMonday || (date.getUTCHours() < 9 ? 0 : 7);
  date.setUTCDate(date.getUTCDate() + days);
  return { keyword, when: date.toISOString().slice(0, 10) + ' 09:00' };
}

(() => {
  const form = document.querySelector('#contact-form');
  if (!form || !['localhost', '127.0.0.1', '[::1]'].includes(location.hostname)) return;
  document.querySelector('#contact-demo').hidden = false;
  const output = form.querySelector('output');
  const submit = form.querySelector('button');
  const panel = document.querySelector('#mail-preview');
  const list = panel.querySelector('div');
  const fields = form.elements;
  const batches = new Map();
  const fileField = fields.namedItem('attachment');
  const report = text => { output.textContent = text; };
  form.addEventListener('input', () => report(''));
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const values = new FormData(form);
    const subject = values.get('subject').trim();
    const message = values.get('message').trim();
    if (!subject || !message) return report(ui('Please enter a subject and message.', '请填写主题和留言内容。'));
    const file = fileField.files[0];
    if (file) {
      if (fileField.files.length !== 1 || !/\.pdf$/i.test(file.name) || file.size > 10000000)
        return report(ui('Choose one PDF no larger than 10 MB.', '请选择一个不超过 10 MB 的 PDF 文件。'));
      try {
        if (await file.slice(0, 5).text() !== '%PDF-') return report(ui('This file does not have a PDF header.', '文件格式不符合 PDF 要求，请重新选择。'));
      } catch {
        return report(ui('Could not read the attachment. Please choose the file again.', '无法读取附件，请重新选择文件。'));
      }
    }
    const {keyword, when} = contactSchedule(subject, message);
    const kind = keyword ? ui('Priority', '优先发送') : ui('Weekly digest', '每周汇总');
    let batch = keyword ? null : batches.get(when);
    if (!batch) {
      batch = document.createElement('details');
      batch.append(document.createElement('summary'));
      list.prepend(batch);
      if (!keyword) batches.set(when, batch);
    }
    const item = document.createElement('article');
    item.textContent = [
      ui('Subject: ', '主题：') + subject,
      ui('From: ', '发件人：') + [values.get('name').trim(), values.get('email')].filter(Boolean).join(' · '),
      file ? ui('Attachment: ', '附件：') + file.name : '',
      keyword ? ui('Matched keyword: ', '匹配到的关键词：') + keyword : '',
      '\n' + message
    ].filter(Boolean).join('\n');
    batch.append(item);
    batch.open = true;
    batch.firstChild.textContent = when + ' · ' + kind + (keyword ? '' : ' (' + (batch.childElementCount - 1) + ')');
    panel.hidden = false;
    report(kind + (keyword ? ' (“' + keyword + '”)' : '') + ' · ' + when + ui(' Beijing time. Simulation only.', '（北京时间），仅供模拟。'));
    form.reset();
    output.scrollIntoView({block: 'nearest'});
  });
  panel.querySelector('button').addEventListener('click', () => {
    list.replaceChildren();
    batches.clear();
    panel.hidden = true;
    report('');
    fields.namedItem('subject').focus();
  });
  submit.disabled = false;
})();
