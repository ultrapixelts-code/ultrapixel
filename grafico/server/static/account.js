/* Account aziendale per lo studio (pagina /prova): registrazione con dati di fatturazione e P.IVA verificata, accesso con codice via mail, giri gratuiti. */
(function(){
var UP=window.UP;if(!UP)return;var LG=UP.LG,el=UP.el,$=function(s,r){return(r||document).querySelector(s)};
var A={
it:{signin:'Accedi',signup:'Registrati',out:'Esci',title:'Entra nello studio',sub:'Registra la tua azienda: i primi {n} giri di proposte sono gratuiti. I dati servono per il preventivo e l’eventuale fattura.',
 tabNew:'Nuova azienda',tabOld:'Ho già un account',email:'Email di lavoro',ref:'Nome e cognome',country:'Paese',vat:'Partita IVA',vatOk:'Verificata nel registro europeo VIES',vatKo:'Partita IVA non trovata nel registro europeo VIES: controlla il numero',vatNa:'Registro VIES non raggiungibile ora: la verifichiamo noi',
 comp:'Ragione sociale',addr:'Indirizzo',cap:'CAP',city:'Città',sdi:'Codice SDI',pec:'oppure PEC',phone:'Telefono (facoltativo)',
 terms:'Accetto l’informativa privacy e le condizioni dello studio: {n} giri gratuiti, poi i giri successivi sono a pagamento (scalati dall’eventuale ordine di stampa).',
 go:'Ricevi il codice',codeT:'Controlla la mail',codeS:'Ti abbiamo mandato un codice di 6 cifre a {e}. Vale 15 minuti.',code:'Codice',enter:'Entra',again:'Rimanda il codice',test:'Modalità prova (mail non ancora attiva): il codice è',
 errEmail:'Email non valida.',errFields:'Compila i campi obbligatori.',errVat:'Partita IVA non valida nel registro europeo.',errSdi:'Per l’Italia serve il codice SDI (7 caratteri) o una PEC.',errCode:'Codice errato o scaduto.',errNone:'Nessun account con questa email: registrati.',errGen:'Qualcosa non ha funzionato: riprova.',errMany:'Troppi tentativi: riprova tra un po’.',
 left:'{n} giri gratuiti rimasti',left1:'1 giro rimasto',left0:'Giri esauriti',unlock:'Richiedi lo sblocco di altri giri',compT:'Dati della tua azienda',compS:'Servono per prepararti il preventivo e l’eventuale fattura. Li chiediamo una volta sola.',saveC:'Salva e continua',entryS:'Inserisci la tua email di lavoro: ti mandiamo un codice e sei dentro. I primi {n} giri di proposte sono gratuiti.',termsL:'Condizioni',payT:'Sblocca altri giri',payS:'Continua a lavorare sulle tue proposte con l’AI: altri {n} giri di modifiche e nuove proposte, con foto realistiche.',payWhat:['{n} giri di proposte e modifiche','Foto realistiche sul tuo contenitore','L’importo viene scalato dall’ordine di stampa'],payNet:'Imponibile',payVat:'IVA',payTot:'Totale',payM:'Carta · Apple Pay · Google Pay · PayPal · Bonifico SEPA',payGo:'Paga in modo sicuro',payBy:'Pagamento gestito da Stripe. Fattura emessa da UltraPixel S.R.L.',paySoon:'Il pagamento online è in attivazione: richiedi lo sblocco e ti attiviamo i giri noi.',buy:'Sblocca {n} giri · {t}',vatInc:'IVA inclusa',vatNo:'IVA non applicata (inversione contabile / extra UE)',buyNote:'Pagamento sicuro con carta (Stripe). Ricevi la fattura da UltraPixel; l’importo viene scalato dall’eventuale ordine di stampa.',paidOk:'Pagamento ricevuto: aggiunti {n} giri. Puoi continuare.',paidWait:'Pagamento in verifica: se i giri non compaiono tra un minuto, ricarica la pagina.',buyErr:'Il pagamento non è disponibile adesso: riprova tra poco o scrivici a info@ultrapixel.it.',unlockSent:'Richiesta inviata: ti scriviamo noi a breve.',needAcc:'Per iniziare registra la tua azienda o accedi.'},
en:{signin:'Sign in',signup:'Sign up',out:'Sign out',title:'Enter the studio',sub:'Register your company: the first {n} rounds of proposals are free. We use your details for the quote and any invoice.',
 tabNew:'New company',tabOld:'I have an account',email:'Work email',ref:'Full name',country:'Country',vat:'VAT number',vatOk:'Verified in the EU VIES register',vatKo:'VAT number not found in the EU VIES register: please check it',vatNa:'VIES register unavailable right now: we will check it',
 comp:'Company name',addr:'Address',cap:'Postcode',city:'City',sdi:'SDI code',pec:'or PEC',phone:'Phone (optional)',
 terms:'I accept the privacy notice and studio terms: {n} free rounds, further rounds are paid (deducted from any print order).',
 go:'Get the code',codeT:'Check your email',codeS:'We sent a 6-digit code to {e}. It is valid for 15 minutes.',code:'Code',enter:'Enter',again:'Send the code again',test:'Test mode (email not active yet): the code is',
 errEmail:'Invalid email.',errFields:'Please fill in the required fields.',errVat:'VAT number not valid in the EU register.',errSdi:'For Italy we need the SDI code (7 characters) or a PEC address.',errCode:'Wrong or expired code.',errNone:'No account with this email: please sign up.',errGen:'Something went wrong: please try again.',errMany:'Too many attempts: please try again later.',
 left:'{n} free rounds left',left1:'1 round left',left0:'No rounds left',unlock:'Request more rounds',compT:'Your company details',compS:'We need them to prepare your quote and any invoice. We ask only once.',saveC:'Save and continue',entryS:'Enter your work email: we send you a code and you are in. The first {n} rounds of proposals are free.',termsL:'Terms',payT:'Unlock more rounds',payS:'Keep working on your proposals with the AI: {n} more rounds of changes and new proposals, with realistic photos.',payWhat:['{n} rounds of proposals and changes','Realistic photos on your container','The amount is deducted from the print order'],payNet:'Net',payVat:'VAT',payTot:'Total',payM:'Card · Apple Pay · Google Pay · PayPal · SEPA transfer',payGo:'Pay securely',payBy:'Payment handled by Stripe. Invoice issued by UltraPixel S.R.L.',paySoon:'Online payment is being activated: request the unlock and we will add the rounds for you.',buy:'Unlock {n} rounds · {t}',vatInc:'VAT included',vatNo:'No VAT charged (reverse charge / non-EU)',buyNote:'Secure card payment (Stripe). UltraPixel sends you the invoice; the amount is deducted from any print order.',paidOk:'Payment received: {n} rounds added. You can continue.',paidWait:'Payment being verified: if the rounds do not appear within a minute, reload the page.',buyErr:'Payment is not available right now: please try again shortly or write to info@ultrapixel.it.',unlockSent:'Request sent: we will get back to you shortly.',needAcc:'To start, register your company or sign in.'},
fr:{signin:'Se connecter',signup:'S’inscrire',out:'Se déconnecter',title:'Entrer dans le studio',sub:'Enregistrez votre entreprise : les {n} premiers tours de propositions sont gratuits. Vos données servent au devis et à une éventuelle facture.',
 tabNew:'Nouvelle entreprise',tabOld:'J’ai déjà un compte',email:'E-mail professionnel',ref:'Prénom et nom',country:'Pays',vat:'Numéro de TVA',vatOk:'Vérifié dans le registre européen VIES',vatKo:'Numéro de TVA introuvable dans VIES : vérifiez-le',vatNa:'Registre VIES indisponible : nous le vérifierons',
 comp:'Raison sociale',addr:'Adresse',cap:'Code postal',city:'Ville',sdi:'Code SDI',pec:'ou PEC',phone:'Téléphone (facultatif)',
 terms:'J’accepte la politique de confidentialité et les conditions du studio : {n} tours gratuits, les suivants sont payants (déduits d’une éventuelle commande).',
 go:'Recevoir le code',codeT:'Vérifiez vos e-mails',codeS:'Nous avons envoyé un code à 6 chiffres à {e}. Il est valable 15 minutes.',code:'Code',enter:'Entrer',again:'Renvoyer le code',test:'Mode test (e-mail pas encore actif) : le code est',
 errEmail:'E-mail non valide.',errFields:'Remplissez les champs obligatoires.',errVat:'Numéro de TVA non valide dans le registre européen.',errSdi:'Pour l’Italie, il faut le code SDI (7 caractères) ou une PEC.',errCode:'Code erroné ou expiré.',errNone:'Aucun compte avec cet e-mail : inscrivez-vous.',errGen:'Une erreur est survenue : réessayez.',errMany:'Trop de tentatives : réessayez plus tard.',
 left:'{n} tours gratuits restants',left1:'1 tour restant',left0:'Tours épuisés',unlock:'Demander d’autres tours',compT:'Les données de votre entreprise',compS:'Elles servent à préparer votre devis et une éventuelle facture. Nous les demandons une seule fois.',saveC:'Enregistrer et continuer',entryS:'Saisissez votre e-mail professionnel : nous vous envoyons un code et vous entrez. Les {n} premiers tours de propositions sont gratuits.',termsL:'Conditions',payT:'Débloquer d’autres tours',payS:'Continuez à travailler vos propositions avec l’IA : {n} tours supplémentaires de modifications et de nouvelles propositions, avec photos réalistes.',payWhat:['{n} tours de propositions et modifications','Photos réalistes sur votre contenant','Le montant est déduit de la commande d’impression'],payNet:'HT',payVat:'TVA',payTot:'Total',payM:'Carte · Apple Pay · Google Pay · PayPal · Virement SEPA',payGo:'Payer en toute sécurité',payBy:'Paiement géré par Stripe. Facture émise par UltraPixel S.R.L.',paySoon:'Le paiement en ligne est en cours d’activation : demandez le déblocage et nous ajoutons les tours.',buy:'Débloquer {n} tours · {t}',vatInc:'TVA incluse',vatNo:'Sans TVA (autoliquidation / hors UE)',buyNote:'Paiement sécurisé par carte (Stripe). UltraPixel vous envoie la facture ; le montant est déduit d’une éventuelle commande.',paidOk:'Paiement reçu : {n} tours ajoutés. Vous pouvez continuer.',paidWait:'Paiement en cours de vérification : si les tours n’apparaissent pas d’ici une minute, rechargez la page.',buyErr:'Le paiement n’est pas disponible pour le moment : réessayez bientôt ou écrivez à info@ultrapixel.it.',unlockSent:'Demande envoyée : nous vous répondons rapidement.',needAcc:'Pour commencer, enregistrez votre entreprise ou connectez-vous.'},
de:{signin:'Anmelden',signup:'Registrieren',out:'Abmelden',title:'Ins Studio',sub:'Registrieren Sie Ihr Unternehmen: Die ersten {n} Vorschlagsrunden sind kostenlos. Ihre Daten dienen für Angebot und eventuelle Rechnung.',
 tabNew:'Neues Unternehmen',tabOld:'Ich habe ein Konto',email:'Geschäftliche E-Mail',ref:'Vor- und Nachname',country:'Land',vat:'USt-IdNr.',vatOk:'Im EU-Register VIES bestätigt',vatKo:'USt-IdNr. im EU-Register VIES nicht gefunden: bitte prüfen',vatNa:'VIES-Register gerade nicht erreichbar: wir prüfen sie',
 comp:'Firmenname',addr:'Adresse',cap:'PLZ',city:'Ort',sdi:'SDI-Code',pec:'oder PEC',phone:'Telefon (optional)',
 terms:'Ich akzeptiere Datenschutzhinweise und Studio-Bedingungen: {n} kostenlose Runden, weitere Runden sind kostenpflichtig (werden mit einem Druckauftrag verrechnet).',
 go:'Code erhalten',codeT:'E-Mail prüfen',codeS:'Wir haben einen 6-stelligen Code an {e} gesendet. Er gilt 15 Minuten.',code:'Code',enter:'Einloggen',again:'Code erneut senden',test:'Testmodus (E-Mail noch nicht aktiv): der Code lautet',
 errEmail:'Ungültige E-Mail.',errFields:'Bitte Pflichtfelder ausfüllen.',errVat:'USt-IdNr. im EU-Register ungültig.',errSdi:'Für Italien wird der SDI-Code (7 Zeichen) oder eine PEC benötigt.',errCode:'Code falsch oder abgelaufen.',errNone:'Kein Konto mit dieser E-Mail: bitte registrieren.',errGen:'Etwas hat nicht geklappt: bitte erneut versuchen.',errMany:'Zu viele Versuche: bitte später erneut.',
 left:'{n} kostenlose Runden übrig',left1:'1 Runde übrig',left0:'Keine Runden mehr',unlock:'Weitere Runden anfragen',compT:'Ihre Firmendaten',compS:'Wir brauchen sie für Ihr Angebot und eine eventuelle Rechnung. Wir fragen nur einmal.',saveC:'Speichern und weiter',entryS:'Geben Sie Ihre geschäftliche E-Mail ein: Wir senden Ihnen einen Code und Sie sind drin. Die ersten {n} Vorschlagsrunden sind kostenlos.',termsL:'Bedingungen',payT:'Weitere Runden freischalten',payS:'Arbeiten Sie mit der KI weiter an Ihren Vorschlägen: {n} weitere Runden mit Änderungen und neuen Vorschlägen, mit realistischen Fotos.',payWhat:['{n} Runden Vorschläge und Änderungen','Realistische Fotos auf Ihrem Behälter','Der Betrag wird mit dem Druckauftrag verrechnet'],payNet:'Netto',payVat:'MwSt.',payTot:'Gesamt',payM:'Karte · Apple Pay · Google Pay · PayPal · SEPA-Überweisung',payGo:'Sicher bezahlen',payBy:'Zahlung über Stripe. Rechnung von UltraPixel S.R.L.',paySoon:'Die Online-Zahlung wird gerade aktiviert: fordern Sie die Freischaltung an, wir schalten die Runden frei.',buy:'{n} Runden freischalten · {t}',vatInc:'inkl. MwSt.',vatNo:'ohne MwSt. (Reverse Charge / Nicht-EU)',buyNote:'Sichere Kartenzahlung (Stripe). Die Rechnung kommt von UltraPixel; der Betrag wird mit einem Druckauftrag verrechnet.',paidOk:'Zahlung erhalten: {n} Runden hinzugefügt. Sie können weitermachen.',paidWait:'Zahlung wird geprüft: Wenn die Runden nicht innerhalb einer Minute erscheinen, laden Sie die Seite neu.',buyErr:'Zahlung gerade nicht verfügbar: bitte gleich erneut versuchen oder an info@ultrapixel.it schreiben.',unlockSent:'Anfrage gesendet: wir melden uns in Kürze.',needAcc:'Registrieren Sie Ihr Unternehmen oder melden Sie sich an, um zu starten.'}
}[LG]||null;if(!A)return;
/* conferma dell'accesso, nello studio (la stessa cosa arriva anche per email) */
var W={it:'✓ Accesso attivo. Hai {n} giri gratuiti per modificare le proposte o chiederne di nuove. Ti abbiamo mandato una mail di benvenuto.',
 en:'✓ You are signed in. You have {n} free rounds to change the proposals or ask for new ones. We have sent you a welcome email.',
 fr:'✓ Accès activé. Vous avez {n} tours gratuits pour modifier les propositions ou en demander de nouvelles. Nous vous avons envoyé un e-mail de bienvenue.',
 de:'✓ Zugang aktiv. Sie haben {n} kostenlose Runden, um die Vorschläge zu ändern oder neue anzufordern. Wir haben Ihnen eine Willkommens-E-Mail geschickt.'};
var GRATIS=2,acc=null,mode='new',stage='form',sentTo='',testCode='';
var ATTR=(function(){var k='up_sattr',a=null;try{a=JSON.parse(sessionStorage.getItem(k)||'null')}catch(e){}var q=new URLSearchParams(location.search);
  if(!a||q.get('utm_source')){var r=document.referrer&&document.referrer.indexOf(location.origin)!==0?document.referrer:'';
    a={landing_page:location.origin+location.pathname+(q.get('lang')?'?lang='+q.get('lang'):''),utm_source:q.get('utm_source')||'',utm_medium:q.get('utm_medium')||'',utm_campaign:q.get('utm_campaign')||'',referrer:r||(a&&a.referrer)||''};
    try{sessionStorage.setItem(k,JSON.stringify(a))}catch(e){}}return a})();
/* Google Tag Manager (dataLayer): sign_up, login, begin_checkout, purchase. The email is trimmed and lowercased; Tag Manager hashes it. */
function track(o){if(window.upEvent)upEvent(o)}
function page(p,t){if(window.upPage)upPage(p,t)}
var PAESI=['IT','FR','DE','AT','BE','BG','HR','CY','CZ','DK','EE','FI','GR','IE','LV','LT','LU','MT','NL','PL','PT','RO','SK','SI','ES','SE','CH','GB','NO','US'];
var NAMES;try{NAMES=new Intl.DisplayNames([LG],{type:'region'})}catch(e){NAMES=null}
function pname(c){try{return NAMES?NAMES.of(c):c}catch(e){return c}}
function vcode(c){return c==='GR'?'EL':c}
function post(u,b){return fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},credentials:'same-origin',body:JSON.stringify(b)}).then(function(r){return r.json().then(function(j){return{ok:r.ok,status:r.status,j:j}})})}

var css=document.createElement('style');css.textContent=
'.accb{display:flex;align-items:center;gap:10px}.accb .who2{font:400 10px var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--gra);text-align:right;line-height:1.35}.accb .who2 b{display:block;color:var(--ink);font-weight:500;max-width:220px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}'+
'.accb button{border:1px solid var(--hair);background:none;border-radius:999px;padding:7px 12px;font:400 10px var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--tgt);cursor:pointer}.accb button.pri{background:var(--ink);color:var(--cer);border-color:var(--ink)}'+
'#accd{max-width:min(760px,96vw)}.atabs{display:flex;gap:18px;border-bottom:1px solid var(--hair)}.atabs button{border:0;background:none;padding:10px 0;font:400 11px var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--tgt);cursor:pointer}.atabs button[aria-pressed=true]{color:var(--ink);box-shadow:inset 0 -1px 0 var(--ink)}'+
'.vat{font-size:12.5px;margin-top:2px}.vat.ok{color:#2d7a4b}.vat.ko{color:#9b1c1c}.vat.na{color:var(--tgt)}.form label.chk{display:flex;gap:10px;align-items:flex-start;font:400 13px/1.45 var(--body);text-transform:none;letter-spacing:0;color:var(--gra)}.paywall .btn{justify-self:start}.chk input{margin-top:3px}.aerr{color:#9b1c1c;font-size:13px;min-height:18px}'+
'.codein{font:500 28px var(--mono)!important;letter-spacing:.4em!important;text-align:center;max-width:260px}.testc{background:#fff6d6;border:1px solid #ecd27a;padding:10px 12px;font-size:13px}.testc b{font-family:var(--mono);letter-spacing:.2em}'+
'.paywall{border:1px solid var(--ink);background:var(--white);padding:16px;max-width:780px;display:grid;gap:12px}'+
'#payd{max-width:min(620px,96vw)}.pgrid{display:grid;grid-template-columns:1fr 1fr;gap:20px;align-items:start}.pwhat{margin:0;padding:0;list-style:none;display:grid;gap:8px}.pwhat li{font-size:14px;color:var(--gra);padding-left:20px;position:relative}.pwhat li::before{content:"✓";position:absolute;left:0;color:#2d7a4b}'+
'.ptot{border:1px solid var(--hair);background:var(--white);padding:12px 14px;display:grid;gap:6px}.ptot div{display:flex;justify-content:space-between;gap:12px;font-size:13.5px;color:var(--gra)}.ptot b{font-weight:500;color:var(--ink);text-align:right}.ptot .tt{border-top:1px solid var(--hair);padding-top:8px;font-size:16px;color:var(--ink)}.ptot .tt b{font-weight:700}'+
'.pm{margin:0;font:400 10.5px var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--tgt)}.prow{display:grid;gap:8px;justify-items:start}.pby{margin:0;font-size:12px;color:var(--tgt)}'+
'@media(max-width:560px){.pgrid{grid-template-columns:1fr}}'+
'@media(max-width:700px){.accb .who2{display:none}}';
document.head.appendChild(css);

/* intestazione: chi è entrato e quanti giri restano */
var hb=el('div','accb'),hdr=document.querySelector('header');hdr.insertBefore(hb,hdr.querySelector('.lgs'));
function giriTxt(a){var n=a.giri_rimasti;return n<=0?A.left0:n===1?A.left1:A.left.replace('{n}',n)}
function head(){hb.innerHTML='';if(acc){var w=el('span','who2');w.appendChild(el('b',null,acc.ragione||acc.email));w.appendChild(document.createTextNode(giriTxt(acc)));hb.appendChild(w);
    var o=el('button',null,A.out);o.type='button';o.onclick=function(){post('/api/account/esci',{}).then(function(){acc=null;head()})};hb.appendChild(o)}
  else{var b=el('button','pri',A.signin);b.type='button';b.onclick=function(){open('new')};hb.appendChild(b)}}

var dlg=el('dialog');dlg.id='accd';var box=el('div','dlg');dlg.appendChild(box);document.body.appendChild(dlg);
var F={email:'',referente:'',paese:{it:'IT',fr:'FR',de:'DE',en:'GB'}[LG]||'IT',piva:'',ragione:'',indirizzo:'',cap:'',citta:'',sdi:'',pec:'',telefono:'',ok:false},vatState=null,vatT=null,err='';
function open(m){mode=m||'new';stage='form';err='';page(m==='azienda'?'/company-details':'/sign-in',m==='azienda'?'Company details':'Sign in');if(mode==='azienda'&&acc&&acc.dati){for(var k in acc.dati)if(acc.dati[k])F[k]=acc.dati[k];if(acc.dati.paese)F.paese=acc.dati.paese==='EL'?'GR':acc.dati.paese}draw();if(!dlg.open)dlg.showModal()}
function inp(lbl,k,opt){var l=el('label',opt&&opt.full?'full':'');l.appendChild(el('span',null,lbl+(opt&&opt.req?' *':'')));var i=el('input');i.value=F[k]||'';if(opt&&opt.type)i.type=opt.type;if(opt&&opt.ac)i.autocomplete=opt.ac;
  i.oninput=function(){F[k]=i.value;if(k==='piva'||k==='paese')checkVat()};l.appendChild(i);return l}
function checkVat(){clearTimeout(vatT);var p=F.piva.replace(/[^A-Za-z0-9]/g,'');if(p.length<8){vatState=null;showVat();return}
  vatT=setTimeout(function(){post('/api/account/vies',{paese:vcode(F.paese),piva:p}).then(function(x){var j=x.j;vatState=j.valida;
    if(j.valida){if(!F.ragione&&j.ragione)F.ragione=j.ragione;if(!F.indirizzo&&j.indirizzo)F.indirizzo=j.indirizzo;draw()}else showVat()})},600)}
function showVat(){var v=$('#vatmsg',box);if(!v)return;v.className='vat '+(vatState===true?'ok':vatState===false?'ko':vatState===null&&F.piva.length>=8?'na':'');
  v.textContent=vatState===true?'✓ '+A.vatOk:vatState===false?A.vatKo:'';}
function draw(){box.innerHTML='';var x=el('button','close','×');x.type='button';x.onclick=function(){dlg.close()};box.appendChild(x);
  box.appendChild(el('span','mi','UltraPixel Studio'));box.appendChild(el('h2',null,stage==='code'?A.codeT:mode==='azienda'?A.compT:A.title));
  if(stage==='code'){box.appendChild(el('p','note',A.codeS.replace('{e}',sentTo)));
    if(testCode){var t=el('p','testc');t.appendChild(document.createTextNode(A.test+' '));t.appendChild(el('b',null,testCode));box.appendChild(t)}
    var f=el('form','form'),l=el('label','full'),i=el('input','codein');i.inputMode='numeric';i.autocomplete='one-time-code';i.maxLength=6;i.value=testCode||'';l.appendChild(el('span',null,A.code));l.appendChild(i);f.appendChild(l);
    var e=el('p','aerr full',err);f.appendChild(e);var row=el('div','full'),b=el('button','btn',A.enter),ag=el('button','btn ghost',A.again);ag.type='button';row.appendChild(b);row.appendChild(document.createTextNode(' '));row.appendChild(ag);f.appendChild(row);
    ag.onclick=function(){stage='form';send()};
    f.onsubmit=function(ev){ev.preventDefault();b.disabled=true;post('/api/account/verifica',{email:sentTo,codice:i.value,v:UP.V,lang:LG}).then(function(r){b.disabled=false;
      if(!r.ok){err=A.errCode;draw();return}acc=r.j.account;head();dlg.close();
      track({event:r.j.nuovo?'sign_up':'login',method:'email',app_language:LG,user_data:{email:String(acc&&acc.email||sentTo).trim().toLowerCase()}});
      if(r.j.nuovo){var wm=UP.bubble('ai',UP.T.ai||'UltraPixel AI',(W[LG]||W.en).replace('{n}',acc?acc.giri_rimasti:GRATIS));UP.log.appendChild(wm);document.body.classList.add('chat');$('#hero')&&($('#hero').style.display='none');UP.scroll()}page('/prompt','Prompt');if(r.j.lead)lead(r.j.lead);if(pending){var p=pending;pending=null;p()}})};
    box.appendChild(f);setTimeout(function(){i.focus()},50);return}
  box.appendChild(el('p','note',mode==='azienda'?A.compS:A.entryS.replace('{n}',GRATIS)));
  var f=el('form','form');
  if(mode!=='azienda')f.appendChild(inp(A.email,'email',{type:'email',ac:'email',req:1,full:1}));
  if(mode==='azienda'){f.appendChild(inp(A.ref,'referente',{ac:'name',req:1}));
    var lp=el('label');lp.appendChild(el('span',null,A.country+' *'));var s=el('select');s.style.cssText='border:0;border-bottom:1px solid var(--ink);background:transparent;padding:8px 0;font:400 16px var(--body)';
    PAESI.forEach(function(c){var o=el('option',null,pname(c));o.value=c;s.appendChild(o)});s.value=F.paese;s.onchange=function(){F.paese=s.value;draw();checkVat()};lp.appendChild(s);f.appendChild(lp);
    var lv=inp(A.vat,'piva',{req:1});lv.appendChild(el('span','vat'));lv.lastChild.id='vatmsg';f.appendChild(lv);
    f.appendChild(inp(A.comp,'ragione',{ac:'organization',req:1,full:1}));f.appendChild(inp(A.addr,'indirizzo',{ac:'street-address',req:1,full:1}));
    f.appendChild(inp(A.cap,'cap',{ac:'postal-code'}));f.appendChild(inp(A.city,'citta',{ac:'address-level2',req:1}));
    if(F.paese==='IT'){f.appendChild(inp(A.sdi,'sdi',{req:1}));f.appendChild(inp(A.pec,'pec',{type:'email'}))}
    f.appendChild(inp(A.phone,'telefono',{type:'tel',ac:'tel'}))}
  if(mode!=='azienda'){
    var c=el('label','chk full'),cb=el('input');cb.type='checkbox';cb.checked=F.ok;cb.onchange=function(){F.ok=cb.checked};c.appendChild(cb);
    var ct=el('span');ct.innerHTML=A.terms.replace('{n}',GRATIS)+' <a href="/condizioni?lang='+LG+'" target="_blank" rel="noopener">'+A.termsL+'</a> · <a href="'+UP.SITE[LG]+({fr:'confidentialite',de:'datenschutz'}[LG]||'privacy')+'/" target="_blank" rel="noopener">Privacy</a>';c.appendChild(ct);f.appendChild(c)}
  f.appendChild(el('p','aerr full',err));var row=el('div','full'),b=el('button','btn',mode==='azienda'?A.saveC:A.go);row.appendChild(b);f.appendChild(row);
  f.onsubmit=function(ev){ev.preventDefault();send()};box.appendChild(f);showVat()}
function send(){err='';
  if(mode==='azienda'){if(!F.referente.trim()||!F.piva.trim()||!F.ragione.trim()||!F.indirizzo.trim()||!F.citta.trim()){err=A.errFields;draw();return}
    if(F.paese==='IT'&&!/^[A-Za-z0-9]{7}$/.test(F.sdi.trim())&&!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(F.pec.trim())){err=A.errSdi;draw();return}
    var d={lang:LG};for(var k in F)if(k!=='ok'&&k!=='email')d[k]=F[k];d.paese=vcode(F.paese);
    post('/api/account/completa',d).then(function(r){var j=r.j;
      if(!r.ok){err=r.status===429?A.errMany:j.error==='piva'?A.errVat:j.error==='sdi'?A.errSdi:j.error==='campi'?A.errFields:A.errGen;draw();return}
      acc=j.account;head();dlg.close();if(j.lead)lead(j.lead);if(pending){var p=pending;pending=null;p()}}).catch(function(){err=A.errGen;draw()});return}
  var em=F.email.trim().toLowerCase();if(!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(em)){err=A.errEmail;draw();return}
  if(!F.ok){err=A.errFields;draw();return}
  var gb=box.querySelector('form .btn');if(gb){gb.disabled=true;gb.textContent+=' …'}
  post('/api/account/entra',{lang:LG,email:em,paese:vcode(F.paese),attr:ATTR,v:UP.V}).then(function(r){var j=r.j;
    if(!r.ok){err=r.status===429?A.errMany:j.error==='email'?A.errEmail:A.errGen;draw();return}
    sentTo=j.email;testCode=j.prova_codice||'';stage='code';draw()}).catch(function(){err=A.errGen;draw()})}
/* nuova azienda registrata: avviso a info@ (lo manda il browser, come le altre richieste del sito) */
function lead(l){if(!l||!l.endpoint)return;var fd=new FormData();fd.append('name',acc.referente||acc.email);fd.append('company',acc.ragione||'-');fd.append('email',acc.email);fd.append('country',acc.paese||'');
  fd.append('sector','other');fd.append('request_type','studio-registrazione');fd.append('lang',LG);fd.append('message',l.testo);fd.append('source_page',location.origin+location.pathname);
  fd.append('landing_page',location.pathname);fd.append('referrer',document.referrer||'');fd.append('timestamp',new Date().toISOString());fd.append('website','');
  fetch(l.endpoint,{method:'POST',body:fd}).catch(function(){})}

/* collegamenti con la pagina */
var pending=null;
UP.extra={studio:'account'};UP.acc=function(){return acc};
UP.gate=function(){return true};   /* primo giro senza account: decide il server, che risponde 401 quando serve l'email */
UP.after=function(x){var j=x.j;if(j.account){acc=j.account;head()}
  if(x.status===401){acc=null;head();pending=function(){$('#f').requestSubmit()};open('new')}
  if(x.status===402)paywall()};
function eur(v){return v.toLocaleString(LG,{style:'currency',currency:'EUR'})}
var pd=el('dialog');pd.id='payd';var pbx=el('div','dlg');pd.appendChild(pbx);document.body.appendChild(pd);
function payDialog(){var o=(acc&&acc.offerta)||{giri:10,netto:39,iva:0,totale:39,aliquota:0};page('/checkout','Checkout');pbx.innerHTML='';var x=el('button','close','×');x.type='button';x.onclick=function(){pd.close()};pbx.appendChild(x);
  pbx.appendChild(el('span','mi','UltraPixel Studio'));pbx.appendChild(el('h2',null,A.payT));pbx.appendChild(el('p','note',A.payS.replace('{n}',o.giri)));
  var g=el('div','pgrid'),ul=el('ul','pwhat');A.payWhat.forEach(function(t){ul.appendChild(el('li',null,t.replace('{n}',o.giri)))});g.appendChild(ul);
  var tb=el('div','ptot');[[A.payNet,eur(o.netto)],[o.iva>0?A.payVat+' '+Math.round(o.aliquota*100)+'%':A.payVat,o.iva>0?eur(o.iva):A.vatNo],[A.payTot,eur(o.totale)]].forEach(function(r,i){var d=el('div',i===2?'tt':'');d.appendChild(el('span',null,r[0]));d.appendChild(el('b',null,r[1]));tb.appendChild(d)});
  g.appendChild(tb);pbx.appendChild(g);pbx.appendChild(el('p','pm',A.payM));
  var row=el('div','prow');
  if(acc&&acc.pagamenti){var b=el('button','btn',A.payGo+' · '+eur(o.totale));b.type='button';row.appendChild(b);
    b.onclick=function(){if(!acc.completo){pd.close();pending=payDialog;open('azienda');return}b.disabled=true;post('/api/pagamento/crea',{lang:LG}).then(function(r){if(r.ok&&r.j.url){var go=function(){if(!go.done){go.done=1;location.href=r.j.url}};
      track({event:'begin_checkout',value:o.netto,currency:'EUR',item_name:o.giri+' design rounds',eventCallback:go,eventTimeout:1200});setTimeout(go,1500);return}else{b.disabled=false;row.appendChild(el('p','aerr',A.buyErr))}}).catch(function(){b.disabled=false})}}
  else{row.appendChild(el('p','note',A.paySoon));var u=el('button','btn',A.unlock);u.type='button';row.appendChild(u);
    u.onclick=function(){u.disabled=true;lead({endpoint:'https://ultrapixel.it/backend/api/lead.php',testo:'Richiesta di sblocco giri a UltraPixel Studio.\nAzienda: '+(acc&&acc.ragione)+'\nEmail: '+(acc&&acc.email)+'\nP.IVA: '+(acc&&acc.paese)+' '+(acc&&acc.piva)+'\nGiri usati: '+(acc&&acc.giri_usati)});row.appendChild(el('p','note',A.unlockSent))}}
  pbx.appendChild(row);var pby=el('p','pby',A.payBy+' ');var tl=el('a',null,A.termsL);tl.href='/condizioni?lang='+LG;tl.target='_blank';tl.rel='noopener';pby.appendChild(tl);pbx.appendChild(pby);if(!pd.open)pd.showModal()}
function paywall(){var p=el('div','paywall');p.appendChild(el('p','note',A.left0+' · '+(acc&&acc.ragione||'')));
  var b=el('button','btn',A.payT);b.type='button';b.onclick=payDialog;p.appendChild(b);setTimeout(payDialog,400);
  UP.log.appendChild(p);UP.scroll()}
/* ritorno da Stripe: verifica del pagamento e giri aggiunti */
(function(){var qs=new URLSearchParams(location.search),s=qs.get('pagato');if(!s)return;qs.delete('pagato');history.replaceState(null,'',location.pathname+(qs.toString()?'?'+qs:''));
  fetch('/api/pagamento/verifica?s='+encodeURIComponent(s),{credentials:'same-origin'}).then(function(r){return r.json()}).then(function(j){
    if(j.account){acc=j.account;head()}
    /* purchase: once per payment, also if this screen is reloaded or opened again */
    var x=j.acquisto;if(j.pagato&&x){var seen=[];try{seen=JSON.parse(localStorage.getItem('up_tx')||'[]')}catch(e){}
      if(seen.indexOf(x.transaction_id)<0){seen.push(x.transaction_id);try{localStorage.setItem('up_tx',JSON.stringify(seen.slice(-50)))}catch(e){}
        track({event:'purchase',transaction_id:x.transaction_id,value:x.value,currency:x.currency,item_name:x.item_name,user_data:{email:String(acc&&acc.email||'').trim().toLowerCase()}})}}
    var m=UP.bubble('ai',UP.T.ai||'UltraPixel AI',j.pagato?A.paidOk.replace('{n}',acc&&acc.offerta?acc.offerta.giri:''):A.paidWait);UP.log.appendChild(m);UP.scroll()}).catch(function(){})})();
/* "Scelgo questa": i dati li abbiamo già, restano solo quantità, telefono e note */
var pick=$('#pick');
function riempi(){var f=$('#pf');if(!acc||!f)return;
  [['name',acc.referente],['company',acc.ragione],['email',acc.email],['country',acc.paese]].forEach(function(p){var i=f.elements[p[0]];if(i&&p[1]){i.value=p[1];i.required=false;i.closest('label').style.display='none'}})}
new MutationObserver(function(){if(pick.open)riempi()}).observe(pick,{attributes:true,attributeFilter:['open']});
/* chiedere prezzo e bozza non richiede i dati di fatturazione (servono solo per pagare altri giri); il brief guidato parte anche senza account */

fetch('/api/account/me',{credentials:'same-origin'}).then(function(r){return r.json()}).then(function(j){acc=j.account;if(acc)GRATIS=acc.giri_totali;head()}).catch(head);
head();
})();
