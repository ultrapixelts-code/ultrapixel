/* Wine page, visitors from ads. Phones only (CSS shows it under 768 px): a request button fixed to the bottom of the screen.
   It appears once the visitor has scrolled past the first screen and hides while the on-page request form is on screen,
   while the cookie banner is open and while the language suggestion bar is shown, so it never covers them. */
(function(){
  var d=document;
  /* finished-work photos near the top: loaded only when the visitor gets close, so they never slow down the first screen */
  var lz=[].slice.call(d.querySelectorAll('.adw-s img[data-src]')),go=function(i){i.src=i.getAttribute('data-src');i.removeAttribute('data-src')};
  if('IntersectionObserver' in window){var io=new IntersectionObserver(function(es){es.forEach(function(x){if(x.isIntersecting){io.unobserve(x.target);go(x.target)}})},{rootMargin:'300px 0px'});lz.forEach(function(i){io.observe(i)})}else lz.forEach(go);
  var bar=d.getElementById('adbar');if(!bar)return;
  var form=d.getElementById('ad-form'),formOn=false,raf=0;
  if(form&&'IntersectionObserver' in window){new IntersectionObserver(function(es){formOn=es[0].isIntersecting;upd()},{threshold:0}).observe(form)}
  function upd(){
    raf=0;
    var other=d.body.classList.contains('ck-open')||!!d.querySelector('.lhint');
    var show=window.scrollY>window.innerHeight*0.9&&!formOn&&!other;
    if(show===!bar.hidden)return;
    bar.hidden=!show;d.body.classList.toggle('adbar-on',show);
  }
  function req(){if(!raf)raf=requestAnimationFrame(upd)}
  window.addEventListener('scroll',req,{passive:true});window.addEventListener('resize',req);
  new MutationObserver(req).observe(d.body,{attributes:true,attributeFilter:['class'],childList:true});
  upd();
})();
