'use strict';
const $=q=>document.querySelector(q);
const form=$('#auth-form');
let register=false;
function mode(value){
 register=value;
 $('#auth-title').textContent=value?'Create your account':'Welcome back';
 $('#auth-subtitle').textContent=value?'Start tracking expenses in your own wallet.':'Sign in to access your personal wallet.';
 $('#name-field').hidden=!value; $('#confirm-field').hidden=!value; $('#import-field').hidden=!value;
 form.elements.name.required=value; form.elements.confirmation.required=value;
 form.elements.password.minLength=value?12:1; form.elements.password.autocomplete=value?'new-password':'current-password';
 $('#auth-submit').textContent=value?'Create account':'Sign in';
 for(const [id,active] of [['#login-tab',!value],['#register-tab',value]]){$(id).classList.toggle('selected',active);$(id).setAttribute('aria-pressed',String(active));}
 $('#auth-message').hidden=true;
}
$('#register-tab').onclick=()=>mode(true);
$('#login-tab').onclick=()=>mode(false);
$('#show-password').onclick=()=>{const p=$('#password'),show=p.type==='password';p.type=show?'text':'password';$('#show-password').textContent=show?'Hide':'Show';$('#show-password').setAttribute('aria-label',show?'Hide password':'Show password');};
function error(msg){$('#auth-message').hidden=false;$('#auth-message').textContent=msg;}
form.addEventListener('submit',async ev=>{
 ev.preventDefault();$('#auth-message').hidden=true;
 const data={email:form.elements.email.value,password:form.elements.password.value};
 if(register){if(data.password!==form.elements.confirmation.value){error('Passwords do not match.');return;}data.name=form.elements.name.value;data.import_legacy=form.elements.import_legacy.checked;}
 const btn=$('#auth-submit');btn.disabled=true;
 try{
  const r=await fetch('/api/auth/'+(register?'register':'login'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
  const result=await r.json();if(!r.ok)throw Error(result.error||'Unable to sign in.');
  location.replace('/');
 }catch(err){error(err.message);btn.disabled=false;}
});
