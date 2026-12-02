/* UltraPixel — short request forms (samples, contact). Loaded after assets/lead.js, which it does not change.
   1. Sector pages (<body data-sector="wine">) remember their sector for this visit (sessionStorage, no cookies).
      On a short form, an empty sector is filled with the last sector page seen; a ?sector= link (read by lead.js) wins.
   2. "Attach a file" opens the file field.
   3. Wrong or missing fields get a message next to the field, in the language of the page. */
(function(){
  var d=document,K='up_sector';
  var sec=d.body&&d.body.getAttribute('data-sector');
  if(sec){try{sessionStorage.setItem(K,sec)}catch(e){}}
  d.querySelectorAll('form[data-short]').forEach(function(f){
    var sc=f.querySelector('select[name=sector]'),seen='';
    try{seen=sessionStorage.getItem(K)||''}catch(e){}
    if(sc&&!sc.value&&seen&&sc.querySelector('option[value="'+seen+'"]'))sc.value=seen;
    var keep=sc?sc.value:'';
    f.addEventListener('reset',function(){if(sc)setTimeout(function(){sc.value=keep},0)});

    var link=f.querySelector('[data-attach]'),box=f.querySelector('#f-filebox');
    if(link&&box)link.addEventListener('click',function(){box.hidden=false;link.setAttribute('aria-expanded','true');link.parentNode.hidden=true;var i=box.querySelector('input');i&&i.click()});

    var em=f.querySelector('[name=email]'),err=f.querySelector('#f-email-err'),RE=/^[^@\s]+@[^@\s.]+(\.[^@\s.]+)+$/;
    var check=function(){
      if(!em)return true;var v=em.value.trim(),bad=v!==''&&!RE.test(v);
      em.setCustomValidity(bad?f.dataset.badEmail:'');
      if(err){err.textContent=bad?f.dataset.badEmail:'';err.hidden=!bad}
      em.toggleAttribute('aria-invalid',bad);return !bad;
    };
    if(em){em.addEventListener('blur',check);em.addEventListener('input',function(){if(!err||!err.hidden)check()})}
    f.querySelectorAll('[required]').forEach(function(x){
      x.addEventListener('invalid',function(){
        if(x===em&&x.value.trim()){check();return}
        if(x.validity.valueMissing)x.setCustomValidity(f.dataset.required);
        if(x===em&&err){err.textContent=f.dataset.required;err.hidden=false}
      });
      x.addEventListener('input',function(){if(x!==em)x.setCustomValidity('');else if(!x.value.trim()){x.setCustomValidity('');if(err)err.hidden=true}});
    });
    /* runs before lead.js reads the form (capture phase), so a wrong address is caught with its own message */
    f.addEventListener('submit',function(){check()},true);
  });
})();
