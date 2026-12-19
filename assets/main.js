// ===== 中英文切换 =====
// 英文站（/en/）通过 window.LX_FORCE_LANG 锁定为英文，不受 localStorage 影响
var currentLang = (function(){
  if(typeof window!=='undefined' && window.LX_FORCE_LANG) return window.LX_FORCE_LANG;
  try{return localStorage.getItem('lang')||'zh';}catch(e){return 'zh';}
})();
// ===== 采购落地页询价归因：contact.html?src=h13|flywheel|25cr =====
var LP_SOURCE_LABELS = {
  h13: 'H13 模具钢采购页',
  flywheel: '飞轮储能转子锻件采购页',
  '25cr': '25Cr2Ni4MoV 锻件采购页'
};
var lpSourceCode = (function(){
  var m = /[?&]src=(h13|flywheel|25cr)(?:&|$)/.exec(window.location.search);
  return m ? m[1] : '';
})();
var lpSourceLabel = lpSourceCode ? LP_SOURCE_LABELS[lpSourceCode] : '';
function applyLang(lang){
  currentLang = lang;
  try{localStorage.setItem('lang',lang);}catch(e){}
  var en = lang==='en';
  document.documentElement.lang = en?'en':'zh-CN';
  // 页面标题与描述
  var titleEl = document.querySelector('meta[name="og:title"]');
  var tEl = document.querySelector('title');
  if(tEl){
    if(tEl.getAttribute('data-zh')!==null){
      tEl.textContent = en ? tEl.getAttribute('data-en') : tEl.getAttribute('data-zh');
    }
  }
  var descEl = document.querySelector('meta[name="description"]');
  if(descEl && descEl.getAttribute('data-zh')!==null){
    descEl.setAttribute('content', en ? descEl.getAttribute('data-en') : descEl.getAttribute('data-zh'));
  }
  // 文本内容
  document.querySelectorAll('[data-zh]').forEach(function(el){
    var v = el.getAttribute(en?'data-en':'data-zh');
    if(v!==null){el.innerHTML = v;}
  });
  // placeholder
  document.querySelectorAll('[data-zh-ph]').forEach(function(el){
    var v = el.getAttribute(en?'data-en-ph':'data-zh-ph');
    if(v!==null){el.setAttribute('placeholder',v);}
  });
  // 语言按钮
  var btn = document.getElementById('langToggle');
  if(btn){btn.textContent = en?'中文':'EN';}
  // 年份
  var y = new Date().getFullYear();
  document.querySelectorAll('#year').forEach(function(s){s.textContent=y;});
}
var langToggleEl = document.getElementById('langToggle');
// 英文站的「中文」是跳转链接，不再做原地切换
if(langToggleEl && !window.LX_FORCE_LANG){
  langToggleEl.addEventListener('click',function(){
    applyLang(currentLang==='zh'?'en':'zh');
  });
}
// 英文专页的「中文」是跳转链接：先清掉可能残留的英文偏好，避免回中文首页后仍显示英文
if(langToggleEl && window.LX_FORCE_LANG==='en'){
  langToggleEl.addEventListener('click',function(){
    try{localStorage.setItem('lang','zh');}catch(e){}
  });
}

// 移动端菜单
var toggle=document.getElementById('navToggle'),nav=document.getElementById('mainNav');
if(toggle && nav){
  toggle.addEventListener('click',function(){nav.classList.toggle('open');});
}

// 询价表单 → 邮件（仅首页有该表单）
function copyInquiryText(text){
  if(navigator.clipboard && window.isSecureContext){return navigator.clipboard.writeText(text);}
  return new Promise(function(resolve,reject){
    var ta=document.createElement('textarea');
    ta.value=text; ta.setAttribute('readonly',''); ta.style.cssText='position:fixed;left:-9999px;opacity:0';
    document.body.appendChild(ta); ta.select();
    try{document.execCommand('copy')?resolve():reject(new Error('copy failed'));}
    catch(err){reject(err);}
    finally{document.body.removeChild(ta);}
  });
}
var inquiryForm = document.getElementById('inquiryForm');
if(inquiryForm){
  if(lpSourceCode){
    var lpProduct = inquiryForm.querySelector('option[data-src="'+lpSourceCode+'"]');
    if(lpProduct){lpProduct.selected = true;}
  }
  inquiryForm.addEventListener('submit',function(e){
    e.preventDefault();
    var name=document.getElementById('fName').value.trim();
    var company=document.getElementById('fCompany').value.trim();
    var phone=document.getElementById('fPhone').value.trim();
    var email=document.getElementById('fEmail').value.trim();
    var product=document.getElementById('fProduct').value;
    var msg=document.getElementById('fMsg').value.trim();
    var isEn=currentLang==='en';
    var body=isEn
      ?'Name: '+name+'\nCompany: '+company+'\nPhone: '+phone+'\nEmail: '+email+'\nProduct of interest: '+product+'\nRequirements: '+msg
      :'客户称呼：'+name+'\n公司名称：'+company+'\n联系电话：'+phone+'\n电子邮箱：'+email+'\n咨询产品：'+product+'\n需求描述：'+msg;
    var subject=(isEn?'Website inquiry':'网站询价')+' - '+name+' - '+product;
    if(lpSourceLabel){
      body+=(isEn?'\nInquiry source: ':'\n询价来源：')+lpSourceLabel;
      subject+=' ['+lpSourceLabel+']';
    }
    // 询价统一发往 Gmail（页面已不再展示 163，且海外送达率更好）
    var mailTo = 'sales@lxshengda.com';
    var mailtoHref='mailto:'+mailTo+'?subject='+encodeURIComponent(subject)+'&body='+encodeURIComponent(body);
    var gmailHref='https://mail.google.com/mail/?view=cm&fs=1&to='+encodeURIComponent(mailTo)+'&su='+encodeURIComponent(subject)+'&body='+encodeURIComponent(body);

    // mailto 不一定能调起客户端（尤其海外网页邮箱用户）：保留可复制的询价内容 + Gmail 网页写信入口。
    var status=document.getElementById('inquiryStatus');
    if(!status){
      status=document.createElement('div'); status.id='inquiryStatus';
      status.setAttribute('role','status'); status.setAttribute('aria-live','polite');
      inquiryForm.appendChild(status);
    }
    status.hidden=false;
    status.style.cssText='margin-top:14px;padding:14px 16px;border:1px solid rgba(232,89,12,.55);border-left:4px solid #E8590C;border-radius:8px;background:rgba(232,89,12,.10);color:#e8eef5;font-size:13.5px;line-height:1.65';
    status.textContent='';
    var lead=document.createElement('div');
    lead.textContent=isEn
      ?'Your inquiry is prepared. If your email app did not open, copy the message and send it to '+mailTo+', or write it in Gmail below.'
      :'询价内容已生成。如果邮箱客户端没有自动打开，可复制下面的内容发送至 '+mailTo+'，或使用 Gmail 网页版写信。';
    status.appendChild(lead);
    var copyNote=document.createElement('div');
    copyNote.style.cssText='color:#ffb27a;margin:6px 0 4px';
    copyNote.textContent=isEn?'Copying the message…':'正在复制询价内容…';
    status.appendChild(copyNote);
    var actions=document.createElement('div');
    actions.style.cssText='display:flex;flex-wrap:wrap;align-items:center;gap:12px 16px;margin-top:6px';
    status.appendChild(actions);
    var copyBtn=document.createElement('button');
    copyBtn.type='button'; copyBtn.className='btn btn-primary';
    copyBtn.style.cssText='padding:8px 14px;font-size:13px';
    copyBtn.textContent=isEn?'Copy inquiry again':'再次复制询价内容';
    actions.appendChild(copyBtn);
    var gmailLink=document.createElement('a');
    gmailLink.href=gmailHref; gmailLink.target='_blank'; gmailLink.rel='noopener noreferrer';
    gmailLink.style.cssText='color:#ffb27a;font-weight:600;text-decoration:underline';
    gmailLink.textContent=isEn?'Open Gmail compose →':'用 Gmail 网页版写信 →';
    actions.appendChild(gmailLink);
    copyBtn.addEventListener('click',function(){
      copyInquiryText(body).then(function(){
        copyBtn.textContent=isEn?'Copied ✓':'已复制 ✓';
        setTimeout(function(){copyBtn.textContent=isEn?'Copy inquiry again':'再次复制询价内容';},2200);
      }).catch(function(){
        copyBtn.textContent=isEn?'Copy failed':'复制失败';
      });
    });
    copyInquiryText(body).then(function(){
      copyNote.textContent=isEn?'Copied. Paste it into an email to '+mailTo+'.':'已复制，可直接粘贴到发给 '+mailTo+' 的邮件中。';
    }).catch(function(){
      copyNote.textContent=isEn?'Automatic copy was blocked — click “Copy inquiry again”.':'浏览器未允许自动复制，请点击“再次复制询价内容”。';
    });
    if(status.scrollIntoView){status.scrollIntoView({block:'nearest'});}
    window.location.href=mailtoHref;
  });
}

// 灯箱
function openLightbox(src, el){
  var img=document.getElementById('lightboxImg');
  var cap=document.getElementById('lightboxCap');
  var box=document.getElementById('certLightbox');
  if(!img||!box)return;
  img.src=src;
  if(cap){cap.textContent=(el?el.getAttribute(currentLang==='en'?'data-en-cap':'data-zh-cap'):'')||'';}
  box.classList.add('open');
  document.body.style.overflow='hidden';
}
function closeLightbox(e){
  var box=document.getElementById('certLightbox');
  if(!box)return;
  if(e && e.target && e.target.tagName==='IMG')return;
  box.classList.remove('open');
  document.body.style.overflow='';
}
document.addEventListener('keydown',function(e){
  if(e.key==='Escape'){var box=document.getElementById('certLightbox');if(box){box.classList.remove('open');document.body.style.overflow='';}}
});

// 初始化语言
applyLang(currentLang);
