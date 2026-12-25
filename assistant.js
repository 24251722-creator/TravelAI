(() => {
 const panel=document.createElement('section');
 panel.className='card ai-chat';
 panel.innerHTML='<span class="eyebrow">✦ AI Assistant</span><h2>TravelAI чат</h2><p id="aiStatus" role="status">Модель тексерілуде…</p><div id="chatLog" aria-live="polite"></div><form id="chatForm"><label for="chatInput">Сұрағыңыз</label><input id="chatInput" required maxlength="3000" placeholder="Мысалы, Алматыда 2 күнге арзан маршрут ұсын"><button id="chatSend">Жіберу</button></form><button class="secondary" id="clearChat" type="button">Чатты тазалау</button>';
 document.querySelector('main').append(panel);
 const log=panel.querySelector('#chatLog'), form=panel.querySelector('form'), input=panel.querySelector('input'), send=panel.querySelector('#chatSend'), status=panel.querySelector('#aiStatus');
 let history=[];
 function add(role,text){const el=document.createElement('p');el.className='chat-bubble '+role;el.textContent=(role==='user'?'Сіз':'TravelAI')+' · '+text;log.append(el);el.scrollIntoView({block:'nearest'});}
 fetch('/api/ai-status').then(r=>r.json()).then(s=>{status.textContent=s.ready?'● Модель қосылған · '+s.model:'Модель қосылмаған · Ollama орнату нұсқаулығы README файлында.';send.disabled=!s.ready;}).catch(()=>{status.textContent='Серверге қосылу мүмкін болмады.';send.disabled=true;});
 form.onsubmit=async e=>{
  e.preventDefault();const message=input.value.trim();if(!message)return;
  const context=document.querySelector('#result')?.textContent;
  const prompt=message+(history.length===0&&context&&context!=='Жоспар осында көрсетіледі.'?'\nАғымдағы маршрут: '+context.slice(0,2000):'');
  add('user',message);input.value='';send.disabled=true;status.textContent='Жауап дайындалуда…';
  try{const r=await fetch('/api/ai-chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:prompt.slice(0,3000),history})});const data=await r.json();if(!r.ok)throw Error(data.error);add('assistant',data.answer);history.push({role:'user',content:prompt},{role:'assistant',content:data.answer});history=history.slice(-8);status.textContent='● '+data.model;}
  catch(err){status.textContent=err.message;}finally{send.disabled=false;}
 };
 panel.querySelector('#clearChat').onclick=()=>{history=[];log.replaceChildren();};
})();
