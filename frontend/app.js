
// const $ = (id) => document.getElementById(id);
// const TOKEN_KEY = 'twiggy_token';

// let token = sessionStorage.getItem(TOKEN_KEY) || '';

// async function api(path, body, method = 'POST') {
//   const headers = {};

//   if (body !== undefined) {
//     headers['Content-Type'] = 'application/json';
//   }
//   if (token) {
//     headers.Authorization = `Bearer ${token}`;
//   }

//   const response = await fetch(`/api${path}`, {
//     method,
//     headers,
//     ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
//   });

//   const data = await response.json().catch(() => ({}));

//   if (!response.ok) {
//     const detail =
//       typeof data.detail === 'string'
//         ? data.detail
//         : JSON.stringify(data.detail ?? `Request failed (${response.status})`);
//     throw new Error(detail);
//   }

//   return data;
// }

// function show() {
//   const isAuthenticated = Boolean(token);
//   $('auth').hidden = isAuthenticated;
//   $('app').hidden = !isAuthenticated;
// }

// function showError(err) {
//   $('error').textContent = err instanceof Error ? err.message : String(err);
// }

// function clearError() {
//   $('error').textContent = '';
// }

// function clearChatPanels() {
//   $('messages').replaceChildren();
//   $('trace').textContent = '';
// }

// async function auth(isRegister) {
//   clearError();

//   try {
//     const payload = {
//       email: $('email').value,
//       password: $('password').value,
//     };

//     if (isRegister) {
//       Object.assign(payload, {
//         city: $('city').value,
//         diet: $('diet').value,
//         allergens: $('allergens').value
//           .split(',')
//           .map((item) => item.trim())
//           .filter(Boolean),
//         budget: Number($('budget').value),
//         address: $('address').value,
//       });
//     }

//     const data = await api(isRegister ? '/register' : '/login', payload);
//     token = data.token;
//     sessionStorage.setItem(TOKEN_KEY, token);

//     show();
//     await refresh();
//   } catch (err) {
//     showError(err);
//   }
// }

// async function refresh() {
//   const cart = await api('/cart', undefined, 'GET');
//   $('cart').textContent = JSON.stringify(cart, null, 2);
// }

// function appendMessage(sender, text) {
//   const el = document.createElement('div');
//   el.className = 'msg';
//   el.textContent = `${sender}: ${text}`;
//   $('messages').append(el);
//   el.scrollIntoView({ block: 'nearest' });
// }

// function handleStreamEvent(event, trace) {
//   switch (event.type) {
//     case 'tool':
//       trace.push(event.data);
//       $('trace').textContent = JSON.stringify(trace, null, 2);
//       break;

//     case 'final':
//       appendMessage('Genie', event.data.reply);
//       $('cart').textContent = JSON.stringify(event.data.cart, null, 2);
//       $('trace').textContent = JSON.stringify(event.data.trace, null, 2);
//       break;

//     case 'error':
//       throw new Error(
//         typeof event.data === 'string' ? event.data : JSON.stringify(event.data)
//       );

//     default:
//       break;
//   }
// }

// async function streamChat(text) {
//   const response = await fetch('/api/genie/stream', {
//     method: 'POST',
//     headers: {
//       'Content-Type': 'application/json',
//       Authorization: `Bearer ${token}`,
//     },
//     body: JSON.stringify({ message: text }),
//   });

//   if (!response.ok) {
//     throw new Error(`Chat request failed: ${response.status}`);
//   }

//   const reader = response.body.getReader();
//   const decoder = new TextDecoder();
//   const trace = [];
//   let buffer = '';

//   $('trace').textContent = '';

//   while (true) {
//     const { value, done } = await reader.read();
//     if (done) break;

//     buffer += decoder.decode(value, { stream: true });

//     let separatorIndex;
//     while ((separatorIndex = buffer.indexOf('\n\n')) >= 0) {
//       const block = buffer.slice(0, separatorIndex);
//       buffer = buffer.slice(separatorIndex + 2);

//       if (!block.startsWith('data: ')) continue;

//       const event = JSON.parse(block.slice(6));
//       handleStreamEvent(event, trace);
//     }
//   }
// }

// $('chat').addEventListener('submit', async (event) => {
//   event.preventDefault();

//   const input = $('message');
//   const text = input.value.trim();
//   if (!text) return;

//   input.value = '';
//   appendMessage('You', text);
//   clearError();

//   const submitButton = $('chat').querySelector('button');
//   submitButton.disabled = true;

//   try {
//     await streamChat(text);
//   } catch (err) {
//     showError(err);
//   } finally {
//     submitButton.disabled = false;
//   }
// });

// async function resetChat() {
//   try {
//     await api('/genie/reset', {});
//     clearChatPanels();
//     await refresh();
//   } catch (err) {
//     showError(err);
//   }
// }

// function logout() {
//   token = '';
//   sessionStorage.removeItem(TOKEN_KEY);
//   clearChatPanels();
//   show();
// }

// show();
// if (token) {
//   refresh().catch(showError);
// }

// v2
// Change to 'gemini' to use the original streaming agent
// const CHAT_MODE = 'local';

// const LOCAL_ID = 'twiggy_local_conversation';
// const TOKEN_KEY = 'twiggy_token';

// const $ = (id) => document.getElementById(id);

// let token = sessionStorage.getItem(TOKEN_KEY) || '';
// let busy = false;


// // ==========================================
// // 1. Central API request handler
// // ==========================================

// async function api(path, body, method = 'POST') {
//   const headers = {};

//   if (body !== undefined) {
//     headers['Content-Type'] = 'application/json';
//   }

//   if (token) {
//     headers.Authorization = `Bearer ${token}`;
//   }

//   const response = await fetch(`/api${path}`, {
//     method,
//     headers,
//     ...(body !== undefined
//       ? { body: JSON.stringify(body) }
//       : {}),
//   });

//   const data = await response.json().catch(() => ({}));

//   if (!response.ok) {
//     const detail =
//       typeof data.detail === 'string'
//         ? data.detail
//         : JSON.stringify(
//             data.detail ?? `Request failed (${response.status})`
//           );

//     throw Object.assign(new Error(detail), {
//       status: response.status
//     });
//   }

//   return data;
// }


// // ==========================================
// // 2. Authentication visibility
// // ==========================================

// function show() {
//   const isAuthenticated = Boolean(token);

//   $('auth').hidden = isAuthenticated;
//   $('app').hidden = !isAuthenticated;
// }


// // ==========================================
// // 3. Error handling
// // ==========================================

// function showError(err) {
//   $('error').textContent =
//     err instanceof Error ? err.message : String(err);
// }

// function clearError() {
//   $('error').textContent = '';
// }

// function clearChatPanels() {
//   $('messages').replaceChildren();
//   $('trace').textContent = '';
// }


// // ==========================================
// // 4. Login and registration
// // ==========================================

// async function auth(isRegister) {

//   clearError();

//   try {

//     const payload = {
//       email: $('email').value,
//       password: $('password').value,
//     };

//     if (isRegister) {
//       Object.assign(payload, {
//         city: $('city').value,
//         diet: $('diet').value,

//         allergens: $('allergens').value
//           .split(',')
//           .map((item) => item.trim())
//           .filter(Boolean),

//         budget: Number($('budget').value),
//         address: $('address').value,
//       });
//     }

//     const data = await api(
//       isRegister ? '/register' : '/login',
//       payload
//     );

//     // Clear previous user's conversation
//     sessionStorage.removeItem(LOCAL_ID);

//     clearChatPanels();

//     token = data.token;

//     sessionStorage.setItem(TOKEN_KEY, token);

//     show();

//     await refresh();

//   } catch (err) {
//     showError(err);
//   }
// }


// // ==========================================
// // 5. Refresh cart
// // ==========================================
// // ------------Yeah mera code
// // Format Indian currency
// function formatPrice(amount) {

//     return new Intl.NumberFormat('en-IN', {
//         style: 'currency',
//         currency: 'INR',
//         minimumFractionDigits: 0,
//         maximumFractionDigits: 2
//     }).format(amount);

// }

// // Update an individual cart item
// async function updateCartQuantity(dishId, quantity) {

//     if (busy) return;

//     if (!Number.isInteger(quantity) ||
//         quantity < 0 ||
//         quantity > 100) {

//         showError(
//             new Error('Quantity must be between 0 and 100.')
//         );

//         return;
//     }

//     busy = true;

//     clearError();

//     // Disable cart controls during the request
//     const buttons = document.querySelectorAll(
//         '#cart button'
//     );

//     buttons.forEach(button => {
//         button.disabled = true;
//     });

//     try {

//         const result = await localRequest(
//             'chat',
//             {
//                 message: `set quantity ${dishId} ${quantity}`
//             }
//         );

//         if (!result) return;

//         // Handle rejected updates
//         if (result.type !== 'cart') {

//             appendMessage(
//                 'Genie',
//                 result.message || 'Unable to update cart.'
//             );

//             await refresh();

//             return;
//         }

//         // Render updated cart directly
//         renderCart(result.cart);

//         // Update activity panel
//         $('trace').textContent =
//             quantity === 0
//                 ? 'Cart · Item removed'
//                 : 'Cart · Quantity updated';

//     } catch (err) {

//         showError(err);

//         // Retrieve actual cart state after an error
//         await refresh().catch(showError);

//     } finally {

//         busy = false;

//         buttons.forEach(button => {
//             button.disabled = false;
//         });

//     }
// }


// function createQuantityControls(item) {

//     const controls = document.createElement('div');

//     controls.className = 'cart-controls';


//     // Quantity selector
//     const selector = document.createElement('div');

//     selector.className = 'quantity-selector';


//     // Decrease button
//     const minus = document.createElement('button');

//     minus.type = 'button';

//     minus.className = 'quantity-btn';

//     minus.textContent = '−';

//     minus.setAttribute(
//         'aria-label',
//         `Decrease quantity of ${item.name}`
//     );

//     minus.addEventListener('click', () => {

//         updateCartQuantity(
//             item.dish_id,
//             item.quantity - 1
//         );

//     });


//     // Current quantity
//     const quantity = document.createElement('span');

//     quantity.className = 'quantity-value';

//     quantity.textContent = item.quantity;


//     // Increase button
//     const plus = document.createElement('button');

//     plus.type = 'button';

//     plus.className = 'quantity-btn';

//     plus.textContent = '+';

//     plus.disabled = item.quantity >= 100;

//     plus.setAttribute(
//         'aria-label',
//         `Increase quantity of ${item.name}`
//     );

//     plus.addEventListener('click', () => {

//         updateCartQuantity(
//             item.dish_id,
//             item.quantity + 1
//         );

//     });


//     // Remove button
//     const remove = document.createElement('button');

//     remove.type = 'button';

//     remove.className = 'remove-btn';

//     remove.textContent = 'Remove';

//     remove.setAttribute(
//         'aria-label',
//         `Remove ${item.name} from cart`
//     );

//     remove.addEventListener('click', () => {

//         updateCartQuantity(
//             item.dish_id,
//             0
//         );

//     });


//     // Assemble controls
//     selector.append(
//         minus,
//         quantity,
//         plus
//     );

//     controls.append(
//         selector,
//         remove
//     );

//     return controls;
// }


// // Render cart product cards
// function renderCart(cart) {

//     const container = $('cart');

//     const summary = $('cart-summary');

//     const count = $('cart-count');

//     const total = $('cart-total');

//     // Remove previous cart items
//     container.replaceChildren();

//     const items = cart?.items || [];

//     // Calculate total number of items
//     const quantity = items.reduce(
//         (sum, item) => sum + item.quantity,
//         0
//     );

//     count.textContent =
//         `${quantity} ${quantity === 1 ? 'item' : 'items'}`;


//     // Empty cart state
//     if (items.length === 0) {

//         summary.hidden = true;

//         total.textContent = formatPrice(0);

//         const empty = document.createElement('div');

//         empty.className = 'empty-cart';

//         empty.innerHTML = `
//             <div class="empty-cart-icon">🛒</div>
//             <h4>Your cart is empty</h4>
//             <p>Ask Genie to find something delicious.</p>
//         `;

//         container.appendChild(empty);

//         return;
//     }


//     // Display every cart item
//     items.forEach(item => {

//         const card = document.createElement('div');

//         card.className = 'cart-item';

//         card.dataset.dishId = item.dish_id;


//         // Product header
//         const header = document.createElement('div');

//         header.className = 'cart-item-header';


//         // Product name
//         const name = document.createElement('div');

//         name.className = 'cart-item-name';

//         name.textContent = item.name;


//         // Product subtotal
//         const price = document.createElement('div');

//         price.className = 'cart-item-price';

//         price.textContent = formatPrice(
//             item.price * item.quantity
//         );


//         // Unit price
//         const details = document.createElement('div');

//         details.className = 'cart-item-details';

//         details.textContent =
//             `${formatPrice(item.price)} per item`;


//         // Quantity
//         // Interactive quantity controls
//         let qty;

//         if (CHAT_MODE === 'local') {

//           qty  = createQuantityControls(item);

//         } else {

//         qty = document.createElement('div');

//         qty.className = 'cart-item-quantity';

//         qty.textContent = `Qty: ${item.quantity}`;

// }

//         // Assemble product card
//         header.append(name, price);

//         card.append(header, details, qty);

//         container.appendChild(card);

//     });


//     // Display total calculated by backend
//     summary.hidden = false;

//     total.textContent = formatPrice(cart.total);

// }

// // ------------Yeah mera code

// // async function refresh() {

// //   const owner = token;

// //   const cart = await api(
// //     '/cart',
// //     undefined,
// //     'GET'
// //   );

// //   if (owner !== token) return;

// //   $('cart').textContent = JSON.stringify(
// //     cart,
// //     null,
// //     2
// //   );
// // }
// async function refresh() {

//     const owner = token;

//     const cart = await api(
//         '/cart',
//         undefined,
//         'GET'
//     );

//     if (owner !== token) return;

//     renderCart(cart);

// }








// // ==========================================
// // 6. Display chat messages
// // ==========================================

// function appendMessage(sender, text) {

//   const el = document.createElement('div');

//   el.className = 'msg';

//   el.style.whiteSpace = 'pre-wrap';

//   el.textContent = `${sender}: ${text}`;

//   $('messages').append(el);

//   el.scrollIntoView({
//     block: 'nearest'
//   });
// }


// // ==========================================
// // 7. Existing Gemini stream event handler
// // ==========================================

// function handleStreamEvent(event, trace) {

//   switch (event.type) {

//     case 'tool':

//       trace.push(event.data);

//       $('trace').textContent = JSON.stringify(
//         trace,
//         null,
//         2
//       );

//       break;


//     case 'final':

//       appendMessage(
//         'Genie',
//         event.data.reply
//       );

//       renderCart(event.data.cart);

//       $('trace').textContent = JSON.stringify(
//         event.data.trace,
//         null,
//         2
//       );

//       break;


//     case 'error':

//       throw new Error(
//         typeof event.data === 'string'
//           ? event.data
//           : JSON.stringify(event.data)
//       );


//     default:
//       break;
//   }
// }


// // ==========================================
// // 8. Existing Gemini streaming
// // ==========================================

// async function streamChat(text) {

//   const response = await fetch('/api/genie/stream', {

//     method: 'POST',

//     headers: {
//       'Content-Type': 'application/json',
//       Authorization: `Bearer ${token}`,
//     },

//     body: JSON.stringify({
//       message: text
//     }),

//   });

//   if (!response.ok) {
//     throw new Error(
//       `Chat request failed: ${response.status}`
//     );
//   }

//   const reader = response.body.getReader();

//   const decoder = new TextDecoder();

//   const trace = [];

//   let buffer = '';

//   $('trace').textContent = '';

//   while (true) {

//     const { value, done } = await reader.read();

//     if (done) break;

//     buffer += decoder.decode(value, {
//       stream: true
//     });

//     let separatorIndex;

//     while (
//       (separatorIndex = buffer.indexOf('\n\n')) >= 0
//     ) {

//       const block = buffer.slice(
//         0,
//         separatorIndex
//       );

//       buffer = buffer.slice(
//         separatorIndex + 2
//       );

//       if (!block.startsWith('data: ')) {
//         continue;
//       }

//       const event = JSON.parse(
//         block.slice(6)
//       );

//       handleStreamEvent(event, trace);
//     }
//   }
// }


// // ==========================================
// // 9. Local agent API requests
// // ==========================================

// async function localRequest(action, body = {}) {

//   const id = sessionStorage.getItem(LOCAL_ID);

//   if (action === 'reset' && !id) {
//     return;
//   }

//   const owner = token;

//   try {

//     const data = await api(
//       '/local/' + action,
//       {
//         ...body,
//         conversation_id: id
//       }
//     );

//     // Ignore responses from previous login sessions
//     if (owner !== token) return;

//     if (!data.conversation_id) {
//       throw new Error(
//         'Missing conversation ID.'
//       );
//     }

//     // Save conversation ID for follow-up messages
//     sessionStorage.setItem(
//       LOCAL_ID,
//       data.conversation_id
//     );

//     return data;

//   } catch (err) {

//     if (owner !== token) return;

//     // Handle conversation loss after backend restart
//     if (
//       err.status === 404 &&
//       id &&
//       /conversation not found/i.test(err.message)
//     ) {

//       sessionStorage.removeItem(LOCAL_ID);

//       clearChatPanels();

//       if (action === 'reset') return;

//       throw new Error(
//         'Conversation expired. Start again and restate ' +
//         'your preferences. Check your cart before checkout.'
//       );
//     }

//     throw err;
//   }
// }


// // ==========================================
// // 10. Send message to local agent
// // ==========================================

// async function sendLocalChat(text) {

//   const data = await localRequest(
//     'chat',
//     {
//       message: text
//     }
//   );

//   if (!data) return;

//   // Handle recommendations and clarification options
//   const choices =
//     data.dishes || data.options || [];

//   let reply = data.message.replace(
//     '1 matching dishes.',
//     '1 matching dish.'
//   );

//   const lines = [reply];


//   // Display recommended dishes
//   choices.forEach((dish, index) => {

//     lines.push(
//       `${index + 1}. ${dish.name}` +
//       ` — ₹${dish.price}` +
//       ` · ${dish.eta} min` +
//       ` · ★ ${dish.rating}` +
//       ` · ${dish.restaurant}`
//     );

//   });


//   // Handle checkout and second confirmation
//   if (
//     data.type === 'order_preview' ||
//     data.type === 'second_confirmation'
//   ) {

//     for (const item of data.cart?.items || []) {

//       lines.push(
//         `${item.quantity} × ${item.name}`
//       );

//     }

//     lines.push(
//       'Reply Yes to confirm or No to cancel checkout.'
//     );
//   }


//   // Handle order placement, tracking and cancellation
//   if (data.order) {

//     lines.push(
//       `Order #${data.order.order_id}` +
//       ` · ${data.order.status}` +
//       ` · ₹${data.order.total}`
//     );

//   }


//   // Display agent response
//   appendMessage(
//     'Genie',
//     lines.join('\n')
//   );


//   // Display local agent activity
//   $('trace').textContent =
//     'Local · ' +
//     data.type.replaceAll('_', ' ');


//   // Update cart after every successful response
//   try {

//     await refresh();

//   } catch {

//     showError(
//       new Error(
//         'Reply received. Cart refresh failed. ' +
//         'Check your cart before repeating any action.'
//       )
//     );

//   }
// }


// // ==========================================
// // 11. Chat form submission
// // ==========================================

// $('chat').addEventListener(
//   'submit',
//   async (event) => {

//     event.preventDefault();

//     const input = $('message');

//     const text = input.value.trim();

//     // Prevent empty and duplicate requests
//     if (!text || busy) return;

//     busy = true;

//     input.value = '';

//     appendMessage('You', text);

//     clearError();

//     const submitButton =
//       $('chat').querySelector('button');

//     submitButton.disabled = true;

//     try {

//       // Select agent mode
//       if (CHAT_MODE === 'local') {

//         await sendLocalChat(text);

//       } else {

//         await streamChat(text);

//       }

//     } catch (err) {

//       showError(err);

//     } finally {

//       busy = false;

//       submitButton.disabled = false;

//     }

//   }
// );


// // ==========================================
// // 12. Reset conversation
// // ==========================================

// async function resetChat() {

//   if (busy) return;

//   busy = true;

//   clearError();

//   try {

//     if (CHAT_MODE === 'local') {

//       await localRequest('reset');

//     } else {

//       await api('/genie/reset', {});

//     }

//     clearChatPanels();

//     await refresh();

//   } catch (err) {

//     showError(err);

//   } finally {

//     busy = false;

//   }
// }


// // ==========================================
// // 13. Logout
// // ==========================================

// function logout() {

//   sessionStorage.removeItem(LOCAL_ID);

//   renderCart({
//     items: [],
//     total: 0
//   });

//   clearError();

//   token = '';

//   sessionStorage.removeItem(TOKEN_KEY);

//   clearChatPanels();

//   show();
// }


// // ==========================================
// // 14. Initialize application
// // ==========================================

// show();

// if (token) {

//   refresh().catch(showError);

// }



'use strict';
const CHAT_MODE = 'local'; // 'gemini' keeps the existing stream endpoint
const local = CHAT_MODE === 'local';
const $ = id => document.getElementById(id);
const store = sessionStorage;
const ID = 'twiggy_local_conversation';
let token = store.twiggy_token || '', busy = false, choices = [], preview = false;
let cart = null, filters = {}, timer, generation = 0;
const money = n => '₹' + Number(n).toLocaleString('en-IN');
function el(tag, text='', cls='') {
  const node = document.createElement(tag);
  node.className = cls;
  node.textContent = text;
  return node;
}
function button(label, fn, cls='', hint=label) {
  const b = el('button', label, cls);
  b.type = 'button';
  b.setAttribute('aria-label',hint);
  b.onclick = () => { if (!busy) fn(); };
  return b;
}
function error(msg='') {
  $('error').textContent = msg;
  $('error').hidden = !msg;
}
async function run(fn) {
  if (busy) return;
  busy = true;
  error();
  $('loading').hidden = false;
  $('app').inert = $('auth').inert = $('nav').inert = true;
  try { await fn(); }
  catch(e) { error(e.message); }
  finally {
    busy = false;
    $('loading').hidden = true;
    $('app').inert = $('auth').inert = $('nav').inert = false;
  }
}
async function api(path, body, stream=false) {
  const r = await fetch('/api'+path,{
    method: body === undefined ? 'GET':'POST',
    headers: {'Content-Type':'application/json', ...(token?{Authorization:'Bearer '+token}:{})},
    body: JSON.stringify(body)
  });
  if (stream && r.ok) return r.body;
  const data = await r.json().catch(()=>null);
  if (!r.ok || !data) {
    const detail = data?.detail;
    if (r.status===404 && /conversation not found/i.test(detail)) {
      store.removeItem(ID);
      welcome();
      throw Error('Session expired. Restate your preferences and check the cart. Nothing was retried.');
    }
    throw Error(typeof detail==='string'?detail:detail?.[0]?.msg || 'Request failed ('+r.status+')');
  }
  return data;
}
function activity(text) {
  $('trace').prepend(el('li',text));
  if ($('trace').children.length>10) $('trace').lastChild.remove();
}
function say(text, cls='reply') {
  const node = el('div',text,cls);
  $('messages').append(node);
  node.scrollIntoView({block:'nearest'});
  return node;
}
function welcome() {
  choices = []; filters = {}; preview = false;
  $('messages').innerHTML = `<div class="hero"><small>TWIGGY • FOOD ASSISTANT</small>
  <h1>What sounds good?</h1><p>Tell me your budget, spice level and how soon you want to eat.</p>
  <svg viewBox="0 0 160 150" aria-hidden="true">
  <ellipse cx="81" cy="131" rx="51" ry="7" fill="#c6d6bc"/>
  <path d="M87 80L128 9M98 80L146 18" stroke="#8a5027" stroke-width="5" stroke-linecap="round"/>
  <circle cx="52" cy="66" r="27" fill="#70a34d"/><circle cx="103" cy="60" r="24" fill="#e46134"/>
  <circle cx="79" cy="62" r="29" fill="#fff7db"/><circle cx="79" cy="61" r="16" fill="#f9b538"/>
  <path d="M12 72H148Q139 128 80 130Q22 128 12 72" fill="#155740"/>
  <path d="M13 75H147" stroke="#ffb769" stroke-width="8" stroke-linecap="round"/>
  <path d="M36 93Q44 111 63 114" stroke="#7ba58b" fill="none" stroke-width="6" stroke-linecap="round"/>
  </svg></div>`;
  $('trace').replaceChildren();
  $('suggestions').replaceChildren();
  for (const t of ['Spicy veg under ₹300','Within 30 minutes','Show my cart'])
    $('suggestions').append(button(t,()=>send(t)));
}
function renderCart(c) {
  cart = c;
  const box = $('cart');
  box.replaceChildren();
  const n = c.items.reduce((a,i)=>a+i.quantity,0);
  $('count').textContent = n+' item'+(n===1?'':'s');
  if (!n) { box.append(el('p','Your cart is empty. Choose a dish to get started.')); return; }
  for (const item of c.items) {
    const card = el('div','','item');
    const head = el('div','','row split');
    head.append(el('h3',item.name),el('b',money(item.price*item.quantity)));
    card.append(head,el('small',item.quantity+' × '+money(item.price)));
    if (local) {
      const row = el('div','','row');
      const set = qty => send('set quantity '+item.dish_id+' '+qty,qty?item.name+' × '+qty:'Remove '+item.name);
      const plus = button('+',()=>set(item.quantity+1),'','Increase '+item.name);
      plus.disabled = item.quantity>=100;
      row.append(button('−',()=>set(item.quantity-1),'','Decrease '+item.name),el('b',item.quantity),plus,
        button('Remove',()=>set(0),'remove','Remove '+item.name));
      card.append(row);
    }
    box.append(card);
  }
  const total = el('div','','row split total');
  total.append(el('span','Total'),el('strong',money(c.total)));
  box.append(total);
  if (filters.limit!=null) box.append(el('small','Chat budget ≤ '+money(filters.limit)));
  if(local) box.append(button('Review order',()=>send('checkout'),'primary'));
}
async function refresh() {
  try { renderCart(await api('/cart')); }
  catch(e) { cart=null; $('cart').replaceChildren(button('Retry cart refresh',()=>run(refresh))); $('count').textContent=''; throw e; }
}
function track(order) {
  clearTimeout(timer);
  const steps=['PLACED','ACCEPTED','PREPARING','OUT_FOR_DELIVERY','DELIVERED'];
  const i=steps.indexOf(order.status), id=order.order_id;
  generation++;
  const box=$('tracking');
  box.hidden=false;
  box.replaceChildren(el('small','ORDER #'+id+' · '+money(order.total)),el('h2',order.status.replaceAll('_',' ').toLowerCase()));
  if(i<0) return;
  const bar=el('progress');
  bar.max=5; bar.value=i+1; bar.setAttribute('aria-label','Order progress');
  box.append(bar,el('small','Step '+(i+1)+' of 5'));
  if(i===4) return;
  const version=generation;
  async function poll() {
    if(version!==generation) return;
    if(busy || document.hidden) { timer=setTimeout(poll,3000); return; }
    try {
      const next=await api('/orders/'+id);
      if(version===generation) track(next);
    } catch {
      if(version===generation) box.append(button('Retry tracking',()=>send('track order '+id)));
    }
  }
  timer=setTimeout(poll,5000);
}
function cards(list) {
  choices=list;
  const grid=el('div','','grid');
  list.forEach((d,i)=>{
    const card=el('div','','dish');
    const row=el('div','','row split');
    row.append(el('strong',money(d.total_price ?? d.price)),button(d.quantity>1?'Add × '+d.quantity:'Add +',()=>send('add the '+(i+1)+' one','Add '+d.name),'pick','Add '+d.name));
    card.append(el('small',(i+1)+'  /  '+d.restaurant),el('h3',d.name),
      el('small','★ '+d.rating+'  ·  '+d.eta+' min  ·  Spice '+d.spice+'/5'),row);
    grid.append(card);
  });
  $('messages').append(grid);
}
function display(data) {
  activity(data.type.replaceAll('_',' '));
  if (data.constraints) filters=data.constraints;
  const list=data.dishes||data.options;
  if(list || ['reset','no_results','order_placed'].includes(data.type)) {
    document.querySelectorAll('.pick').forEach(b=>b.remove());
    choices=[];
  }
  if(data.type==='reset') welcome();
  const node=say(data.message.replace('1 matching dishes.', '1 matching dish.'));
  if(list?.length) cards(list);
  if(data.order) track(data.order);
  preview=['order_preview','second_confirmation'].includes(data.type);
  if(preview) {
    for(const x of data.cart?.items||[]) node.append(el('div',x.quantity+' × '+x.name+' · '+money(x.price*x.quantity)));
    const row=el('div','','row approval');
    row.append(button(data.type==='second_confirmation'?'Confirm again':'Confirm order',()=>send('yes'),'primary'),
      button('Decline',()=>send('no')));
    node.append(row);
    node.scrollIntoView({block:'nearest'});
  }
}
// Match against the current list only. Never treat a number as checkout approval.
function resolve(text) {
  const t=text.toLowerCase().trim();
  if (!choices.length || preview) return {text};
  if (/^[1-5]$/.test(t)) return {text:'add the '+t+' one'};
  const words=t.replace(/^add +/,'').replace(/ +\d+$/,'').match(/[a-z0-9]+/g)||[];
  if(!words.length || (!t.startsWith('add ') && words.length<2)) return {text};
  const hits=choices.filter(d=>{
    const tokens=(d.restaurant+' '+d.name).toLowerCase().match(/[a-z0-9]+/g)||[];
    return words.every(w=>tokens.includes(w));
  });
  if(!hits.length) return {text};
  if(hits.length>1) return {hint:'Several dishes match. Use the Add button on the one you want.'};
  const dish=hits[0];
  if(!t.startsWith('add ')) return {hint:dish.name+' · '+dish.restaurant+' · '+money(dish.total_price ?? dish.price)+'. Use Add on card '+(choices.indexOf(dish)+1)+'.'};
  const qty=Number(t.match(/ (\d+)$/)?.[1]||1);
  if(qty<1 || qty>100) return {hint:'Choose a quantity from 1 to 100.'};
  if(qty===1) return {text:'add the '+(choices.indexOf(dish)+1)+' one'};
  const cost=dish.price*qty;
  if(filters.limit!=null && cost>filters.limit) return {hint:qty+' × '+dish.name+' costs '+money(cost)+', above your '+money(filters.limit)+' limit.'};
  return {hint:'Use Add on card '+(choices.indexOf(dish)+1)+', then adjust the quantity in your cart.'};
}
async function streamChat(text) {
  const stream=await api('/genie/stream',{message:text},true);
  const reader=stream.pipeThrough(new TextDecoderStream()).getReader();
  let buffer='', partial;
  while(true) {
    const {value,done}=await reader.read();
    buffer+=value||'';
    const blocks=buffer.split(/\r?\n\r?\n/);
    buffer=done?'':blocks.pop();
    for(const block of blocks) {
      if(!block.startsWith('data:')) continue;
      const {type,data}=JSON.parse(block.slice(5));
      if(type==='tool') activity(String(data.name||data.tool||'Tool call').replaceAll('_',' '));
      if(type==='delta') { partial??=say(''); partial.textContent+=data.text??data; }
      if(type==='final') { if(partial) partial.textContent=data.reply; else say(data.reply); }
      if(type==='error') throw Error(data.message||String(data));
    }
    if(done) break;
  }
}
function send(text,label=text) {
  return run(async()=>{
    const action=local?resolve(text):{text};
    say(label,'me');
    if(action.hint) {say(action.hint); return;}
    document.querySelectorAll('.approval').forEach(row=>row.remove());
    preview=false;
    if(local) {
      const data=await api('/local/chat',{message:action.text,conversation_id:store.getItem(ID)});
      store.setItem(ID,data.conversation_id);
      display(data);
    } else await streamChat(text);
    await refresh();
  });
}
$('chat').onsubmit=e=>{
  e.preventDefault();
  const text=$('message').value.trim();
  if(!text||busy) return;
  $('message').value='';
  send(text).then(()=>$('message').focus({preventScroll:true}));
};
$('reset').onclick=()=>run(async()=>{
  if(local) {
    if(store[ID]) await api('/local/reset',{conversation_id:store[ID]});
    store.removeItem(ID);
  } else await api('/genie/reset',{});
  welcome(); await refresh();
});
$('switch').onclick=()=>{
  const signup=$('profile').hidden;
  $('profile').hidden=$('profile').disabled=!signup;
  $('title').textContent=signup?'Create an account':'Welcome back';
  $('switch').textContent=signup?'Back to sign in':'Create an account';
  $('signin').textContent=signup?'Register':'Sign in';
};
$('auth').onsubmit=e=>{
  e.preventDefault();
  run(async()=>{
    const signup=!$('profile').hidden;
    const body={email:$('email').value.trim(),password:$('password').value};
    if(signup) Object.assign(body,{diet:$('diet').value,city:$('city').value,address:$('address').value,
      budget:Number($('budget').value),allergens:$('allergens').value.split(',').map(x=>x.trim()).filter(Boolean)});
    const data=await api(signup?'/register':'/login',body);
    token=store.twiggy_token=data.token;
    store.removeItem(ID);
    $('password').value='';
    show(); await refresh();
  });
};
$('logout').onclick=()=>{
  generation++; clearTimeout(timer);
  token=''; store.removeItem('twiggy_token'); store.removeItem(ID);
  $('tracking').hidden=true; $('tracking').replaceChildren(); $('message').value='';
  $('auth').reset(); renderCart({items:[],total:0}); error(); show();
};
function show(){
  $('auth').hidden=!!token;
  $('app').hidden=$('nav').hidden=!token;
  $('mode').textContent=local?'● LOCAL':'STREAM';
  welcome();
}
show();
if(token) run(refresh);
