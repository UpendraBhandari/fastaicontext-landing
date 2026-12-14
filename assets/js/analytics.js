// Google Analytics 4 for fastaicontext.com. The measurement ID is public: it appears in the page of every
// site that uses Google Analytics. Secrets (a Measurement Protocol api_secret, Data API keys) never go here.
(function () {
  var ID = 'G-TEQYB5RJWL';
  if (/X{6}/.test(ID)) return; // not set up yet: stay silent

  // Only the live site reports. A local preview, a test run or a page opened from disk sends nothing.
  if (!/(^|\.)fastaicontext\.com$/.test(location.hostname)) return;

  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { dataLayer.push(arguments); };
  gtag('js', new Date());
  gtag('config', ID);

  var s = document.createElement('script');
  s.async = true;
  s.src = 'https://www.googletagmanager.com/gtag/js?id=' + ID;
  document.head.appendChild(s);

  // "Book a demo" and the contact address are mailto links. Google Analytics does not count those as
  // outbound clicks, so each click sends an event: book_demo_click for a demo request, contact_click otherwise.
  // "Try the demo" opens the hosted demo (demo.fastaicontext.com): each click sends try_demo_click.
  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest && e.target.closest('a[href]');
    if (!a) return;
    var name;
    if (/^mailto:/i.test(a.href)) name = /demo/i.test(a.href) || /book a demo/i.test(a.textContent || '') ? 'book_demo_click' : 'contact_click';
    else if (a.hostname === 'demo.fastaicontext.com') name = 'try_demo_click';
    else return;
    try {
      gtag('event', name, {
        link_text: (a.textContent || '').trim().slice(0, 60),
        page_path: location.pathname
      });
    } catch (err) {}
  }, true);
})();
