/* 全站流量统计集中配置：账号 ID 只需在这里填一次。
   百度统计：https://tongji.baidu.com  →  代码里 hm.js? 后面那串 ID
   Google Analytics 4：https://analytics.google.com  →  G- 开头的衡量 ID
   留空的项不会加载对应脚本，不影响页面。

   已预置的询盘转化事件（只有配置了对应 ID 才会发送）：
   - inquiry_cta_click：点击 contact.html 询价页、mailto 邮箱或 tel 电话链接
   - inquiry_form_submit：提交 contact.html 上的询价表单
   GA4 可在后台把 inquiry_form_submit 标记为关键事件；百度统计看「事件分析」。 */
(function (w, d) {
  var BAIDU_HM_ID = 'b92ab396d68aa1cf64507107475ca98f';   // 例：'ab12cd34ef56ab12cd34ef56ab12cd34'
  var GA4_ID = '';        // 例：'G-ABCD1234EF'

  if (BAIDU_HM_ID) {
    w._hmt = w._hmt || [];
    var hm = d.createElement('script');
    hm.async = true;
    hm.src = 'https://hm.baidu.com/hm.js?' + BAIDU_HM_ID;
    var s = d.getElementsByTagName('script')[0];
    if (s && s.parentNode) { s.parentNode.insertBefore(hm, s); } else { d.head.appendChild(hm); }
  }

  if (GA4_ID) {
    var g = d.createElement('script');
    g.async = true;
    g.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA4_ID;
    d.head.appendChild(g);
    w.dataLayer = w.dataLayer || [];
    w.gtag = function () { w.dataLayer.push(arguments); };
    w.gtag('js', new Date());
    w.gtag('config', GA4_ID);
  }

  function sendEvent(name, params) {
    params = params || {};
    if (GA4_ID && typeof w.gtag === 'function') {
      w.gtag('event', name, params);
    }
    if (BAIDU_HM_ID && w._hmt && typeof w._hmt.push === 'function') {
      w._hmt.push(['_trackEvent', '询盘', name, params.cta_type || params.product || params.page_path || '']);
    }
  }

  function ctaType(a) {
    var explicit = a.getAttribute('data-cta');
    if (explicit) { return explicit; }
    var href = a.getAttribute('href') || '';
    if (href.indexOf('contact.html') !== -1) { return 'inquiry_page'; }
    if (href.indexOf('mailto:') === 0) { return 'email'; }
    if (href.indexOf('tel:') === 0) { return 'phone'; }
    return '';
  }

  function onClick(e) {
    var el = e.target;
    while (el && el !== d && (!el.tagName || el.tagName.toUpperCase() !== 'A')) { el = el.parentNode; }
    if (!el || el === d) { return; }
    var type = ctaType(el);
    if (!type) { return; }
    sendEvent('inquiry_cta_click', {
      cta_type: type,
      link_url: el.getAttribute('href') || '',
      link_text: (el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 80),
      page_path: w.location.pathname
    });
  }

  function bindEvents() {
    if (!BAIDU_HM_ID && !GA4_ID) { return; }
    d.addEventListener('click', onClick, true);
    var form = d.getElementById('inquiryForm');
    if (form) {
      form.addEventListener('submit', function () {
        var product = d.getElementById('fProduct');
        sendEvent('inquiry_form_submit', {
          form_id: 'inquiryForm',
          product: product ? product.value : '',
          page_path: w.location.pathname
        });
      }, true);
    }
  }

  if (d.readyState === 'loading') {
    d.addEventListener('DOMContentLoaded', bindEvents);
  } else {
    bindEvents();
  }
})(window, document);
