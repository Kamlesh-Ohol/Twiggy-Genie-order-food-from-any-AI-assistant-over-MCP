const $=id=>document.getElementById(id); let token=sessionStorage.getItem('twiggy_token')||'';
async function api(path,body,method='POST'){
 const r=await fetch('/api'+path,{method,headers:{'Content-Type':'application/json',...(token?{Authorization:'Bearer '+token}:{})},...(body!==undefined?{body:JSON.stringify(body)}:{})});
 const data=await r.json(); if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:JSON.stringify(data.detail)); return data;
}
function show(){ $('auth').hidden=!!token;$('app').hidden=!token; }
function error(e){$('error').textContent=e.message;}
async function auth(register){try{$('error').textContent='';let body={email:$('email').value,password:$('password').value};if(register)Object.assign(body,{city:$('city').value,diet:$('diet').value,allergens:$('allergens').value.split(',').map(x=>x.trim()).filter(Boolean),budget:Number($('budget').value),address:$('address').value});let d=await api(register?'/register':'/login',body);token=d.token;sessionStorage.setItem('twiggy_token',token);show();await refresh();}catch(e){error(e)}}
async function refresh(){let d=await api('/cart',undefined,'GET');$('cart').textContent=JSON.stringify(d,null,2)}
function msg(w,t){let el=document.createElement('div');el.className='msg';el.textContent=w+': '+t;$('messages').append(el);el.scrollIntoView({block:'nearest'});}
async function streamChat(text){
 const r=await fetch('/api/genie/stream',{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+token},body:JSON.stringify({message:text})});
 if(!r.ok)throw Error('Chat request failed: '+r.status);
 const reader=r.body.getReader(),decoder=new TextDecoder();let buffer='',trace=[];$('trace').textContent='';
 while(true){let {value,done}=await reader.read();if(done)break;buffer+=decoder.decode(value,{stream:true});let idx;
 while((idx=buffer.indexOf('\n\n'))>=0){let block=buffer.slice(0,idx);buffer=buffer.slice(idx+2);if(!block.startsWith('data: '))continue;let event=JSON.parse(block.slice(6));
 if(event.type==='tool'){trace.push(event.data);$('trace').textContent=JSON.stringify(trace,null,2);}
 if(event.type==='final'){msg('Genie',event.data.reply);$('cart').textContent=JSON.stringify(event.data.cart,null,2);$('trace').textContent=JSON.stringify(event.data.trace,null,2);}
 if(event.type==='error')throw Error(event.data);
 }}
}
$('chat').onsubmit=async e=>{e.preventDefault();let text=$('message').value.trim();if(!text)return;$('message').value='';msg('You',text);$('error').textContent='';let btn=$('chat').querySelector('button');btn.disabled=true;try{await streamChat(text);}catch(e){error(e)}finally{btn.disabled=false}};
async function resetChat(){try{await api('/genie/reset',{});$('messages').replaceChildren();$('trace').textContent='';await refresh()}catch(e){error(e)}}
function logout(){token='';sessionStorage.removeItem('twiggy_token');$('messages').replaceChildren();$('trace').textContent='';show()}
show();if(token)refresh().catch(error);
