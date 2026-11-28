/* UltraPixel — lead attribution and request forms.
   Keeps, for this browser session only (sessionStorage, no cookies), where the visit came from:
   landing page, external referrer and utm_source / utm_medium / utm_campaign (e.g. utm_source=chatgpt.com).
   The request form adds them, with a timestamp and the page the visitor came from, to what is sent. */
(function(){
  var K='up_attr',d=document,ss;try{ss=sessionStorage;ss.getItem(K)}catch(e){ss=null}
  var get=function(k){try{return ss?JSON.parse(ss.getItem(k)||'null'):null}catch(e){return null}},put=function(k,v){try{ss&&ss.setItem(k,JSON.stringify(v))}catch(e){}};
  var q=new URLSearchParams(location.search),a=get(K);
  var ext=d.referrer&&d.referrer.indexOf(location.origin)!==0?d.referrer:'';if(!ext){try{ext=sessionStorage.getItem('up_ref')||''}catch(e){}}
  if(!a||q.get('utm_source')){a={landing_page:location.pathname,referrer:ext||(a&&a.referrer)||'',utm_source:q.get('utm_source')||'',utm_medium:q.get('utm_medium')||'',utm_campaign:q.get('utm_campaign')||''};put(K,a)}
  /* Google Tag Manager (ultrapixel.it, ultrapixel.fr): one conversion per request the server has accepted. The event depends on
     "I would like to", not on the page. The email goes to the dataLayer only, trimmed and lowercased; Tag Manager hashes it. */
  var EV={quote:'quote_request',specialist:'quote_request',samples:'sample_request',partner:'partner_request'};
  function conversion(data,hasFile){
    if(!window.upTag)return;var t=data.request_type||'quote';
    var em=data.email||(/@/.test(data.contact||'')?data.contact:'');
    (window.dataLayer=window.dataLayer||[]).push({event:EV[t]||'quote_request',form_topic:t,sector:data.sector_name||'',country:data.country||'',
      page_language:document.documentElement.lang,has_file:hasFile,user_data:{email:String(em).trim().toLowerCase()}});
  }
  var forms=d.querySelectorAll('form[data-form]');
  if(!forms.length){put('up_prev',location.pathname);return}
  var prev=get('up_prev')||'';
  forms.forEach(function(f){
    var set=function(n,v){var i=f.querySelector('[name="'+n+'"]');if(i)i.value=v||''};
    set('source_page',f.hasAttribute('data-here')?location.pathname:prev);set('lang',document.documentElement.lang);set('landing_page',a.landing_page);set('referrer',a.referrer);set('utm_source',a.utm_source);set('utm_medium',a.utm_medium);set('utm_campaign',a.utm_campaign);
    var gc=function(){var m=d.cookie.match(/(?:^|; )up_gclid=([^;]*)/);return m?decodeURIComponent(m[1]):''};
    var t=q.get('topic'),sel=f.querySelector('[name=request_type]');if(t&&sel&&sel.querySelector('option[value="'+t+'"]'))sel.value=t;
    var qm=q.get('msg'),ta=f.querySelector('[name=message]');if(qm&&ta)ta.value=qm;
    var sq=q.get('sector'),sc=f.querySelector('[name=sector]');if(sq&&sc)[].forEach.call(sc.options,function(o){if(o.text===sq||o.value===sq)sc.value=o.value});
    var started=false;f.addEventListener('input',function(){if(!started){started=true;window.upTrack&&upTrack('form_start',{form:f.dataset.track||location.pathname})}});
    var msg=f.querySelector('.form-msg'),say=function(k){msg.textContent=f.dataset[k];msg.hidden=false},btn=f.querySelector('[type=submit]'),busy=false;
    /* short request box: one field for email or phone, and the button says what will happen */
    var cin=f.querySelector('[name=contact]'),okc=function(v){v=v.trim();return /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(v)||(/^[+\d\s().\/-]+$/.test(v)&&v.replace(/\D/g,'').length>=6)};
    var label=function(){var r=f.querySelector('[name=request_type][data-btn]:checked');if(r&&btn)btn.textContent=r.dataset.btn+' \u2197'};
    if(cin)cin.addEventListener('input',function(){cin.setCustomValidity('')});
    [].forEach.call(f.querySelectorAll('[name=request_type][data-btn]'),function(r){r.addEventListener('change',label)});label();
    f.addEventListener('submit',function(e){
      e.preventDefault();if(cin)cin.setCustomValidity(okc(cin.value)?'':(f.dataset.bad||'!'));if(busy||!f.reportValidity())return;
      set('timestamp',new Date().toISOString());set('gclid',gc());
      var data={};new FormData(f).forEach(function(v,k){if(typeof v==='string')data[k]=v});
      if(f.dataset.endpoint){
        /* sent as a form with the file (label artwork) attached, when there is one; the page can add its own (f.upExtra) */
        var fd=new FormData(f);if(typeof f.upExtra==='function')f.upExtra(fd);
        var fl=fd.get('file');if(fl&&typeof fl!=='string'&&!fl.size){fd.delete('file');fl=null}
        if(fl&&fl.size>25*1048576){say('big');return}
        busy=true;if(btn)btn.disabled=true;say('sending');
        fetch(f.dataset.endpoint,{method:'POST',headers:{Accept:'application/json'},body:fd})
          .then(function(r){if(r.status===413)throw 413;if(!r.ok)throw 0;return r.json().catch(function(){return{}})})
          .then(function(j){
            var sc=f.querySelector('[name=sector]'),so=sc&&sc.options?sc.options[sc.selectedIndex]:null;data.sector_name=so?(so.getAttribute('data-en')||so.text):(sc?sc.value:'');
            f.reset();label();f.classList.add('sent');say('sent');window.upTrack&&upTrack('form_success',{request_type:data.request_type,sector:data.sector,file:!!fl});
            if(j&&j.ok&&j.accepted!==false&&!data.website)conversion(data,!!fl);
          })
          .catch(function(x){say(x===413?'big':'error');window.upTrack&&upTrack('form_error',{request_type:data.request_type})})
          .then(function(){busy=false;if(btn)btn.disabled=false});
      }else if(f.dataset.email){
        var body=Object.keys(data).map(function(k){return k+': '+data[k]}).join('\n');
        location.href='mailto:'+f.dataset.email+'?subject='+encodeURIComponent('UltraPixel website — '+data.request_type+' — '+data.company)+'&body='+encodeURIComponent(body);say('mail');
      }else say('none');
    });
  });
})();
