// const $=id=>document.getElementById(id); let token=sessionStorage.getItem('twiggy_token')||'';
// async function api(path,body,method='POST'){
//  const r=await fetch('/api'+path,{method,headers:{'Content-Type':'application/json',...(token?{Authorization:'Bearer '+token}:{})},...(body!==undefined?{body:JSON.stringify(body)}:{})});
//  const data=await r.json(); if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:JSON.stringify(data.detail)); return data;
// }
// function show(){ $('auth').hidden=!!token;$('app').hidden=!token; }
// function error(e){$('error').textContent=e.message;}
// async function auth(register){try{$('error').textContent='';let body={email:$('email').value,password:$('password').value};if(register)Object.assign(body,{city:$('city').value,diet:$('diet').value,allergens:$('allergens').value.split(',').map(x=>x.trim()).filter(Boolean),budget:Number($('budget').value),address:$('address').value});let d=await api(register?'/register':'/login',body);token=d.token;sessionStorage.setItem('twiggy_token',token);show();await refresh();}catch(e){error(e)}}
// async function refresh(){let d=await api('/cart',undefined,'GET');$('cart').textContent=JSON.stringify(d,null,2)}
// function msg(w,t){let el=document.createElement('div');el.className='msg';el.textContent=w+': '+t;$('messages').append(el);el.scrollIntoView({block:'nearest'});}
// async function streamChat(text){
//  const r=await fetch('/api/genie/stream',{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+token},body:JSON.stringify({message:text})});
//  if(!r.ok)throw Error('Chat request failed: '+r.status);
//  const reader=r.body.getReader(),decoder=new TextDecoder();let buffer='',trace=[];$('trace').textContent='';
//  while(true){let {value,done}=await reader.read();if(done)break;buffer+=decoder.decode(value,{stream:true});let idx;
//  while((idx=buffer.indexOf('\n\n'))>=0){let block=buffer.slice(0,idx);buffer=buffer.slice(idx+2);if(!block.startsWith('data: '))continue;let event=JSON.parse(block.slice(6));
//  if(event.type==='tool'){trace.push(event.data);$('trace').textContent=JSON.stringify(trace,null,2);}
//  if(event.type==='final'){msg('Genie',event.data.reply);$('cart').textContent=JSON.stringify(event.data.cart,null,2);$('trace').textContent=JSON.stringify(event.data.trace,null,2);}
//  if(event.type==='error')throw Error(event.data);
//  }}
// }
// $('chat').onsubmit=async e=>{e.preventDefault();let text=$('message').value.trim();if(!text)return;$('message').value='';msg('You',text);$('error').textContent='';let btn=$('chat').querySelector('button');btn.disabled=true;try{await streamChat(text);}catch(e){error(e)}finally{btn.disabled=false}};
// async function resetChat(){try{await api('/genie/reset',{});$('messages').replaceChildren();$('trace').textContent='';await refresh()}catch(e){error(e)}}
// function logout(){token='';sessionStorage.removeItem('twiggy_token');$('messages').replaceChildren();$('trace').textContent='';show()}
// show();if(token)refresh().catch(error);



const $ = (id) => document.getElementById(id);
const TOKEN_KEY = 'twiggy_token';

let token = sessionStorage.getItem(TOKEN_KEY) || '';

async function api(path, body, method = 'POST') {
  const headers = {};

  if (body !== undefined) {
    headers['Content-Type'] = 'application/json';
  }
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`/api${path}`, {
    method,
    headers,
    ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const detail =
      typeof data.detail === 'string'
        ? data.detail
        : JSON.stringify(data.detail ?? `Request failed (${response.status})`);
    throw new Error(detail);
  }

  return data;
}

function show() {
  const isAuthenticated = Boolean(token);
  $('auth').hidden = isAuthenticated;
  $('app').hidden = !isAuthenticated;
}

function showError(err) {
  $('error').textContent = err instanceof Error ? err.message : String(err);
}

function clearError() {
  $('error').textContent = '';
}

function clearChatPanels() {
  $('messages').replaceChildren();
  $('trace').textContent = '';
}

async function auth(isRegister) {
  clearError();

  try {
    const payload = {
      email: $('email').value,
      password: $('password').value,
    };

    if (isRegister) {
      Object.assign(payload, {
        city: $('city').value,
        diet: $('diet').value,
        allergens: $('allergens').value
          .split(',')
          .map((item) => item.trim())
          .filter(Boolean),
        budget: Number($('budget').value),
        address: $('address').value,
      });
    }

    const data = await api(isRegister ? '/register' : '/login', payload);
    token = data.token;
    sessionStorage.setItem(TOKEN_KEY, token);

    show();
    await refresh();
  } catch (err) {
    showError(err);
  }
}

async function refresh() {
  const cart = await api('/cart', undefined, 'GET');
  $('cart').textContent = JSON.stringify(cart, null, 2);
}

function appendMessage(sender, text) {
  const el = document.createElement('div');
  el.className = 'msg';
  el.textContent = `${sender}: ${text}`;
  $('messages').append(el);
  el.scrollIntoView({ block: 'nearest' });
}

function handleStreamEvent(event, trace) {
  switch (event.type) {
    case 'tool':
      trace.push(event.data);
      $('trace').textContent = JSON.stringify(trace, null, 2);
      break;

    case 'final':
      appendMessage('Genie', event.data.reply);
      $('cart').textContent = JSON.stringify(event.data.cart, null, 2);
      $('trace').textContent = JSON.stringify(event.data.trace, null, 2);
      break;

    case 'error':
      throw new Error(
        typeof event.data === 'string' ? event.data : JSON.stringify(event.data)
      );

    default:
      break;
  }
}

async function streamChat(text) {
  const response = await fetch('/api/genie/stream', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ message: text }),
  });

  if (!response.ok) {
    throw new Error(`Chat request failed: ${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  const trace = [];
  let buffer = '';

  $('trace').textContent = '';

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });

    let separatorIndex;
    while ((separatorIndex = buffer.indexOf('\n\n')) >= 0) {
      const block = buffer.slice(0, separatorIndex);
      buffer = buffer.slice(separatorIndex + 2);

      if (!block.startsWith('data: ')) continue;

      const event = JSON.parse(block.slice(6));
      handleStreamEvent(event, trace);
    }
  }
}

$('chat').addEventListener('submit', async (event) => {
  event.preventDefault();

  const input = $('message');
  const text = input.value.trim();
  if (!text) return;

  input.value = '';
  appendMessage('You', text);
  clearError();

  const submitButton = $('chat').querySelector('button');
  submitButton.disabled = true;

  try {
    await streamChat(text);
  } catch (err) {
    showError(err);
  } finally {
    submitButton.disabled = false;
  }
});

async function resetChat() {
  try {
    await api('/genie/reset', {});
    clearChatPanels();
    await refresh();
  } catch (err) {
    showError(err);
  }
}

function logout() {
  token = '';
  sessionStorage.removeItem(TOKEN_KEY);
  clearChatPanels();
  show();
}

show();
if (token) {
  refresh().catch(showError);
}