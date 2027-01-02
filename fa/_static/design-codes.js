// The Design code menu of the sidebar: shows the rules of one design code, or of all of them. The content is marked
// by _ext/design_codes.py and hidden by the style in _templates/page.html, which follows data-design-code of <html>.
// The choice is kept for the other pages and visits.
(function () {
  const root = document.documentElement;

  function start() {
    const select = document.getElementById('design-code');
    if (!select) return;
    const template = document.getElementById('design-code-notice');
    let notice = null;
    if (template) {
      notice = template.content.firstElementChild;
      const title = document.querySelector('article h1');
      if (title) title.after(notice);
      notice.querySelector('button').addEventListener('click', () => choose(''));
    }
    const text = notice && notice.querySelector('span').textContent;

    const hiddenPart = (element) => {
      const code = root.dataset.designCode;
      for (let part = element; code && part; part = part.parentElement) {
        if (part.classList.contains('code-only') && !part.classList.contains('code-' + code)) return part;
      }
      return null;
    };
    const target = (hash) => hash.length > 1 && document.getElementById(decodeURIComponent(hash.slice(1)));

    function show() {
      const code = root.dataset.designCode || '';
      select.value = code;
      if (notice) {
        notice.hidden = !code;
        notice.querySelector('span').textContent = text.replace('{code}', select.selectedOptions[0].text);
      }
      // the contents of the page leave out the hidden sections
      for (const link of document.querySelectorAll('.toc-tree a[href^="#"]')) {
        link.parentElement.hidden = Boolean(hiddenPart(target(link.hash)));
      }
    }

    function choose(code) {
      if (code) root.dataset.designCode = code;
      else delete root.dataset.designCode;
      try { localStorage.setItem('design-code', code); } catch (e) { /* private mode: for this page only */ }
      const url = new URL(location);
      if (url.searchParams.has('code')) { // or reloading would bring the old choice back
        url.searchParams.delete('code');
        history.replaceState(history.state, '', url);
      }
      show();
    }

    // a link to a rule of another code: show all of them, or it would lead nowhere
    function reveal() {
      const element = target(location.hash);
      if (element && hiddenPart(element)) {
        choose('');
        element.scrollIntoView();
      }
    }

    select.addEventListener('change', () => choose(select.value));
    window.addEventListener('hashchange', reveal);
    document.addEventListener('click', (event) => { // the link of the current address again: no hashchange
      const link = event.target.closest('a[href*="#"]');
      if (link && link.href === location.href) reveal();
    });
    select.closest('label').hidden = false;
    show();
    reveal();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
