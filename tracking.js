/* 全站流量统计集中配置：账号 ID 只需在这里填一次，全站立即生效。
   百度统计：https://tongji.baidu.com  →  代码里 hm.js? 后面的 16 位十六进制 ID
   Google Analytics 4：https://analytics.google.com  →  G- 开头的衡量 ID
   留空的项不会加载对应脚本，不影响页面。 */
(function (w, d) {
  var BAIDU_HM_ID = '';   // 例：'ab12cd34ef56ab12cd34ef56ab12cd34'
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
})(window, document);
