(function(){"use strict";const D={orgId:"",token:void 0,theme:"light",position:"right",language:"vi",apiBase:"http://localhost:8000/api/v1"};function it(){if(typeof window>"u"||!window.location)return D.apiBase;const{protocol:s,host:r}=window.location;return r?`${s}//${r}/api/v1`:D.apiBase}function rt(s){const l=(typeof window<"u"?window:{}).ChatWidgetConfig||{},f=(v,W)=>{if(s&&s.getAttribute(W)!=null)return s.getAttribute(W)},m=l.apiBase??f("apiBase","data-api-base"),c=m!=null&&String(m).trim()!==""?String(m).replace(/\/$/,""):it(),b=l.wsBase??f("wsBase","data-ws-base")??c.replace(/^http/,"ws");return{orgId:l.orgId??f("orgId","data-org-id")??D.orgId,token:l.token??f("token","data-token")??D.token,commerceEndpoint:l.commerceEndpoint??f("commerceEndpoint","data-commerce-endpoint"),commerceHistoryEndpoint:l.commerceHistoryEndpoint??f("commerceHistoryEndpoint","data-commerce-history-endpoint"),orderNotificationsEndpoint:l.orderNotificationsEndpoint??f("orderNotificationsEndpoint","data-order-notifications-endpoint"),guestId:l.guestId??f("guestId","data-guest-id"),sessionScope:l.sessionScope??f("sessionScope","data-session-scope"),theme:l.theme??f("theme","data-theme")??D.theme,position:l.position??f("position","data-position")??D.position,language:l.language??f("language","data-language")??D.language,apiBase:c,wsBase:b}}const st="chat-widget-root",ct=!0;function lt(s=ct){const r=document.createElement("div");r.id=st,r.style.cssText="position:relative;z-index:9999;";let l=r;s&&r.attachShadow&&(l=r.attachShadow({mode:"closed"}));const f=document.createElement("div");f.className="chat-widget-inner",l instanceof ShadowRoot?l.appendChild(f):r.appendChild(f);const m=document.createElement("style");m.setAttribute("data-chat-widget-styles",""),l instanceof ShadowRoot?l.insertBefore(m,f):f.insertBefore(m,f.firstChild);function c(v){m.textContent=v}function b(){r.parentNode&&r.parentNode.removeChild(r)}return{root:r,mountPoint:f,shadowRoot:l instanceof ShadowRoot?l:null,injectStyles:c,destroy:b}}function dt(s){return{open(){s.open()},close(){s.close()},destroy(){s.destroy()},getConfig(){return s.getConfig&&s.getConfig()||{}}}}const tn="modulepreload",nn=function(s){return"/"+s},an={},ut=function(r,l,f){let m=Promise.resolve();function c(b){const v=new Event("vite:preloadError",{cancelable:!0});if(v.payload=b,window.dispatchEvent(v),!v.defaultPrevented)throw b}return m.then(b=>{for(const v of b||[])v.status==="rejected"&&c(v.reason);return r().catch(c)})},je="chat_widget_",qe=je+"guest_id",pt=je+"conversation_id";function _e(s,r){return r?s+":"+r:s}function ft(s){return typeof localStorage>"u"?null:localStorage.getItem(_e(qe,s))}function Pe(s,r){typeof localStorage>"u"||localStorage.setItem(_e(qe,r),s)}function He(s,r){if(typeof localStorage>"u")return;const l=_e(pt,r);s==null?localStorage.removeItem(l):localStorage.setItem(l,s)}function Be(){return"xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g,s=>{const r=Math.random()*16|0;return(s==="x"?r:r&3|8).toString(16)})}let V=null;async function gt(){if(V)return V;try{V=(await ut(()=>import("https://cdn.jsdelivr.net/npm/marked@12.0.0/lib/marked.esm.js"),void 0)).marked,V.setOptions({breaks:!0,gfm:!0})}catch(s){console.warn("Failed to load marked.js:",s)}return V}function mt(s){if(!s)return"";const r=document.createElement("template");r.innerHTML=String(s);const l=r.content;return l.querySelectorAll("script, style, iframe, object, embed, form").forEach(f=>f.remove()),l.querySelectorAll("*").forEach(f=>{for(const m of Array.from(f.attributes)){const c=m.name.toLowerCase(),b=(m.value||"").trim().toLowerCase();if(c.startsWith("on")){f.removeAttribute(m.name);continue}(c==="href"||c==="src")&&b.startsWith("javascript:")&&f.removeAttribute(m.name)}}),r.innerHTML}function A(s){const r=document.createElement("div");return r.textContent=s==null?"":String(s),r.innerHTML}function ze(s){return s?V?mt(V.parse(s)):A(s).replace(/\*\*(.+?)\*\*/g,"<strong>$1</strong>").replace(/\*(.+?)\*/g,"<em>$1</em>").replace(/\n/g,"<br>"):""}const be="Đang kết nối bạn với nhân viên hỗ trợ...",We="chat_widget_handler_mode";function G(s){return!!(s&&s.scrollHeight-s.clientHeight-s.scrollTop<=24)}function Y(s){s&&(s.scrollTop=s.scrollHeight)}function bt(s,r,l){const{containerDestroy:f,clearGlobal:m}=l||{},c=e=>s.querySelector("#"+e),b=r.apiBase,v=r.wsBase,W=typeof window<"u"&&(window.location.hostname==="localhost"||window.location.hostname==="127.0.0.1");function C(...e){W&&typeof console<"u"&&typeof console.log=="function"&&console.log("[ChatWidget][dev]",...e)}const E=r.sessionScope;let h=r.guestId||ft(E),I=null,R=[];const ee=[],Re="chat_widget_orders_read:"+r.orgId+":"+E;let re=0,se=0,Ue,Ce=!1,ce=!1;if(r.orderNotificationsEndpoint)try{se=Number(localStorage.getItem(Re))||0}catch{}let he=!1,x="ai_handling",Ee=!1,k=null,M=null,K=0,T=!1,O=null,F=null,j=null,le=null,J=0,te="ai",X=!1;const De=new Set;let ne=!1;function St(){try{const e=sessionStorage.getItem(We);if(e==="ai"||e==="staff")return e}catch{}return"ai"}function Ct(e){try{sessionStorage.setItem(We,e)}catch{}}function ae(e){return e==null||e===""||e==="none"?"ai_handling":String(e).toLowerCase()}function xe(e,t=!0){te=e==="staff"?"staff":"ai",t&&Ct(te),$t(),It()}async function Ve(e){const t=await fetch(`${b}/chat/handling-mode`,{method:"POST",headers:ue(),body:JSON.stringify({guest_id:h,org_id:r.orgId,mode:e==="staff"?"staff":"ai",language:r.language||"vi"})});let n={};try{n=await t.json()}catch{}if(!t.ok)throw new Error(n.detail||"handling-mode failed");return n.success===!1&&n.staff_unavailable?(x=ae(n.status),X=!1,xe("ai",!0),z(n.message||""),U(),N(),n):(x=ae(n.status),X=x!=="ai_handling",n.staff_id&&(O=n.staff_id,F=n.staff_name||null),U(n.staff_name),n)}async function Et(e){const t=e==="staff"?"staff":"ai";if(t!==te&&!(!I&&!await Te())){try{const n=await Ve(t);if(n&&n.success===!1)return}catch{z((r.language||"vi")==="en"?"Could not switch mode. Please try again.":"Không thể đổi chế độ xử lý. Vui lòng thử lại.");return}xe(t,!0),N()}}function Z(){xe(x==="staff_handling"?"staff":"ai",!0)}function H(){return te==="staff"||x==="staff_handling"}function $t(){s.querySelectorAll('[data-action="set-handler"]').forEach(e=>{const n=e.getAttribute("data-value")===te;e.classList.toggle("active",n),e.setAttribute("aria-pressed",n?"true":"false")})}function It(){const e=c("staff-waiting-panel");if(!e)return;const t=te==="staff";e.hidden=!t,e.classList.toggle("show",t)}function Lt(){return!0}function N(){const e=c("handler-btn-staff"),t=c("handler-mode-toggle"),n=Lt();e&&(e.hidden=!n,e.setAttribute("aria-hidden","false")),t&&t.classList.toggle("staff-option-available",n)}let de=null,w={org_name:"AI Assistant",org_slug:null,welcome_message:null,placeholder_text:"Nhập tin nhắn",custom_commands:[],theme:null,proactive_chat:{enabled:!1,delay_seconds:30,greeting_message:null}};function At(e){const t=e&&typeof e=="object"?e:{},n=(a,i)=>typeof t[a]=="string"&&t[a].trim()!==""?t[a].trim():i;return{primary_color:n("primary_color","#1e3a5f"),background_theme:n("background_theme","default"),ai_bubble_bg:n("ai_bubble_bg","#ffffff"),ai_bubble_text:n("ai_bubble_text","#1e293b"),customer_bubble_bg:n("customer_bubble_bg",""),customer_bubble_text:n("customer_bubble_text","#ffffff"),staff_bubble_bg:n("staff_bubble_bg","#eff6ff"),staff_bubble_text:n("staff_bubble_text","#1e40af")}}function $e(){const e=c("chatbot-proactive-teaser"),t=c("chatbot-proactive-teaser-text");if(!e||!t)return;const n=Ie(w.proactive_chat),a=typeof n.greeting_message=="string"&&n.greeting_message.trim()!==""?n.greeting_message.trim():"",i=!T&&n.enabled&&a!=="";e.hidden=!i,i&&(t.textContent=a)}function Tt(){const e=At(w.theme),t=s;t.style.setProperty("--primary",e.primary_color),t.style.setProperty("--primary-hover",e.primary_color),t.style.setProperty("--primary-border",`${e.primary_color}66`),t.style.setProperty("--primary-muted",`${e.primary_color}1A`),t.style.setProperty("--bubble-ai-bg",e.ai_bubble_bg),t.style.setProperty("--bubble-ai-text",e.ai_bubble_text),t.style.setProperty("--bubble-customer-bg",e.customer_bubble_bg!==""?e.customer_bubble_bg:e.primary_color),t.style.setProperty("--bubble-customer-text",e.customer_bubble_text),t.style.setProperty("--bubble-staff-bg",e.staff_bubble_bg),t.style.setProperty("--bubble-staff-text",e.staff_bubble_text);const n={default:"#f8fafc","gradient-blue":"linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%)","gradient-green":"linear-gradient(135deg, #ecfdf5 0%, #d1fae5 100%)",dark:"#0f172a",minimal:"#f8fafc"},a=n[e.background_theme]||n.default,i=c("chatbot-messages"),o=c("welcome-section");i&&(i.style.background=a),o&&(o.style.background=a)}function Ie(e){const t=e&&typeof e=="object"?e:{},n=t.enabled,a=n===!0||n==="true"||n===1;let i=Number(t.delay_seconds);Number.isFinite(i)||(i=30),i=Math.min(600,Math.max(5,i));const o=t.greeting_message,u=typeof o=="string"&&o.trim()!==""?o.trim():null;return{enabled:a,delay_seconds:i,greeting_message:u}}async function Nt(){try{if(r.orgId){const e=await fetch(`${b}/settings/widget/public/${encodeURIComponent(String(r.orgId).trim())}`);if(!e.ok){typeof console<"u"&&console.warn&&console.warn("[ChatWidget] Public settings HTTP",e.status,b);return}const t=await e.json();w={...w,...t},w.proactive_chat=Ie(t.proactive_chat!=null?t.proactive_chat:w.proactive_chat),Mt()}}catch(e){typeof console<"u"&&console.warn&&console.warn("[ChatWidget] Public settings fetch failed",e)}}function Mt(){const e=c("org-title");e&&w.org_name&&(e.textContent=w.org_name);const t=c("chatbot-input");if(t){const i=(r.language||"vi")==="en",o=(w.placeholder_text||"").trim();o?t.placeholder=o:t.placeholder=i?"Type a message":"Nhập tin nhắn",ie(t)}N();const n=c("welcome-section"),a=c("welcome-org-name");if(a&&w.org_name&&(a.textContent=w.org_name),n&&w.welcome_message!=null&&w.welcome_message!==""){const i=c("welcome-intro");i&&(i.textContent=w.welcome_message)}else if(n){const i=c("welcome-intro"),o=w.proactive_chat,u=o&&typeof o.greeting_message=="string"&&o.greeting_message.trim()!==""?o.greeting_message.trim():"";i&&u&&(i.textContent=u)}Tt(),$e(),Ot()}function Le(){de&&(clearTimeout(de),de=null,C("Cleared proactive auto-open timer."))}function Ot(){Le();const e=Ie(w.proactive_chat);if(w.proactive_chat=e,!e.enabled){C("Proactive auto-open disabled.");return}if(T){C("Skip proactive auto-open because widget is already open.");return}const t=e.delay_seconds,n=Date.now();C(`Scheduling proactive auto-open in ${t}s.`),de=setTimeout(()=>{de=null;const a=Date.now()-n;T?C(`Timer fired after ${Math.round(a/1e3)}s but widget already open.`):(C(`Auto-opening widget after ${Math.round(a/1e3)}s.`),Ae())},t*1e3)}function Ge(){if(c("command-suggestions"))return;const e=s.querySelector(".chatbot-input .input-wrapper");if(!e)return;const t=document.createElement("div");t.id="command-suggestions",t.className="command-suggestions",t.style.cssText="display:none;position:absolute;bottom:100%;left:0;right:0;margin-bottom:8px;background:white;border:1px solid #e2e8f0;border-radius:12px;box-shadow:0 4px 12px rgba(0,0,0,0.1);max-height:200px;overflow-y:auto;z-index:9999;";const n=e.parentElement;n?(n.style.position="relative",n.insertBefore(t,e)):(e.style.position="relative",e.appendChild(t))}function jt(){const e=[];if(Array.isArray(w.custom_commands)&&w.custom_commands.length>0)for(const t of w.custom_commands)e.push({name:t.name.startsWith("/")?t.name:"/"+t.name,label:t.label,message:t.message,type:"custom",disabled:!1});return e}function qt(e=""){const t=c("command-suggestions");if(!t)return;const n=jt(),a=(e&&e.length>1?e.slice(1):"").toLowerCase(),i=a?n.filter(o=>o.name.toLowerCase().replace(/^\//,"").includes(a)):n;if(i.length===0){t.style.display="none";return}t.innerHTML=i.map(o=>{const u=o.disabled?"true":"",d=o.disabled?"0.6":"1";return`<div class="command-item" data-command="${A(o.name)}" data-type="${o.type}" data-disabled="${u}" ${o.message?`data-message="${A(o.message)}"`:""} style="padding:10px 14px;cursor:${o.disabled?"default":"pointer"};border-bottom:1px solid #f1f5f9;transition:background 0.15s;opacity:${d}">
        <div style="font-weight:500;color:#6366f1;font-size:13px;">${A(o.name)}</div>
        <div style="font-size:12px;color:#64748b;">${A(o.label)}</div>
      </div>`}).join(""),t.querySelectorAll(".command-item").forEach(o=>{o.getAttribute("data-disabled")==="true"||(o.addEventListener("mouseenter",()=>{o.style.background="#f8fafc"}),o.addEventListener("mouseleave",()=>{o.style.background=""}),o.addEventListener("mousedown",d=>{d.preventDefault()}),o.addEventListener("click",()=>{Pt(o.getAttribute("data-command"),o.getAttribute("data-type"),o.getAttribute("data-message"))}))}),t.style.display="block"}function ye(){const e=c("command-suggestions");e&&(e.style.display="none")}function Pt(e,t,n){const a=c("chatbot-input");a&&(t==="custom"&&n?(a.value=n,ye(),a.focus({preventScroll:!0}),pe()):(a.value=e,ye(),a.focus({preventScroll:!0})))}function Ht(e){const t=(e&&e.target?e.target.value:"")||"";t.startsWith("/")?(Ge(),qt(t)):ye()}async function Bt(){h||(h=Be(),Pe(h,E)),Ge(),r.orderNotificationsEndpoint&&(Je(),Ue=setInterval(Je,3e3)),await Nt(),gt()}function ue(){const e={"Content-Type":"application/json"};return r.token&&(e.Authorization="Bearer "+r.token),e}function Ae(){Le();const e=c("chatbot-widget-container"),t=c("chatbot-widget-button"),n=c("chat-icon"),a=c("close-icon");!e||!t||(e.classList.add("open"),e.setAttribute("aria-hidden","false"),t.classList.add("open"),n&&(n.style.display="none"),a&&(a.style.display="block"),T=!0,$e(),K=0,Ke(),ve(),Ye().then(()=>{const i=c("chatbot-input");i&&(ie(i),i.focus({preventScroll:!0}))}))}function we(){const e=c("chatbot-widget-container"),t=c("chatbot-widget-button"),n=c("chat-icon"),a=c("close-icon");!e||!t||(e.classList.remove("open"),e.setAttribute("aria-hidden","true"),t.classList.remove("open"),n&&(n.style.display="block"),a&&(a.style.display="none"),T=!1,$e())}function zt(){const e=c("chatbot-widget-container");e&&e.classList.contains("open")?we():Ae()}let oe=null;function Ye(){return oe??=Wt().finally(()=>{oe=null}),oe}async function Wt(){try{if(!h){C("loadConversation: guestId chưa có, bỏ qua");return}const e=r.orgId!=null&&String(r.orgId).trim()!==""?`&org_id=${encodeURIComponent(String(r.orgId).trim())}`:"";C("loadConversation: gọi API history",{guestId:h,orgParam:e});const[t]=await Promise.all([fetch(`${b}/chat/history?guest_id=${encodeURIComponent(h)}${e}`,{headers:ue()}).then(a=>a.ok?a.json():null).catch(()=>null),Dt()]);if(!t&&!R.length&&!ee.length)throw new Error("Không tải được lịch sử hội thoại.");C("loadConversation: nhận data",{conversation_id:t?.conversation_id,messageCount:t?.messages?.length??0,status:t?.status});const n=Array.isArray(t?.messages)?t.messages:[];if(t&&(I=t.conversation_id||null,x=ae(t.status),X=x!=="ai_handling",He(I,E)),n.length||R.length||ee.length){const a=c("welcome-section");a&&(a.style.display="none");const i=c("chatbot-messages"),o=i?.querySelectorAll(".message, .staff-assignment-card"),u=!o?.length||G(i),d=i?.scrollTop??0;o?.forEach(p=>p.remove()),O=null,F=null,j=null,le=null,J=0;let g=null;const y=R.length||ee.length?[...n,...R,...ee].sort((p,_)=>p.created_at.localeCompare(_.created_at)):n;for(const p of y){if(p.orderNotification){Fe(p,!1);continue}if(p.local){Ze(p,!1),p.sender==="customer"&&J++;continue}if(p.metadata&&p.metadata.type==="staff_assignment")g=p.metadata.staff_name,O=p.metadata.staff_id,F=g,le=new Date(p.created_at).getTime(),j=null,Me(p.content,p.metadata.staff_name,p.created_at,!1);else{if(p.sender==="customer"&&J++,p.sender==="staff"){const _=new Date(p.created_at).getTime();(!j||_>j)&&(j=_)}if(p.sender==="system"&&(p.content||"").trim()===be&&O)continue;B(p.sender,p.content,p.created_at,!1)}}U(g),u?Y(i):i&&(i.scrollTop=d)}else{C("loadConversation: không có hội thoại cũ → hiện welcome screen");const a=c("welcome-section");a&&(a.style.display="block"),J=0,O=null,F=null,j=null,le=null}I&&(Ne(),Z()),N()}catch(e){C("loadConversation: lỗi",e&&(e.message||e));const t=c("welcome-section");t&&(t.style.display="block"),J=0,X=!1,O=null,F=null,j=null,le=null,N()}}function Ke(){if(!(!r.orderNotificationsEndpoint||re<=se)){se=re;try{localStorage.setItem(Re,String(se))}catch{}}}function Fe(e,t=!0){const n=c("chatbot-messages"),a=t&&G(n),i=B("ai",e.content,e.created_at,t,!0,!1)?.querySelector(".bubble");if(!i)return;const o=document.createElement("a");o.href="/#orders",o.textContent="Xem đơn hàng",o.addEventListener("click",we),i.append(document.createElement("br"),o),a&&Y(n)}async function Je(){if(!(Ce||ce||!E)){Ce=!0;try{const e=new URL(r.orderNotificationsEndpoint,window.location.origin);if(e.origin!==window.location.origin)return;let t;do{e.searchParams.set("scope",E),e.searchParams.set("after",String(re));const n=await fetch(e,{credentials:"same-origin",signal:AbortSignal.timeout(5e3)});if(!n.ok||ce)return;const a=await n.json();if(ce||!Array.isArray(a.messages)||!Number.isSafeInteger(a.cursor))return;for(const i of a.messages){const o={...i,orderNotification:!0};ee.push(o),oe||Fe(o),!T&&i.id>se&&K++}t=a.more&&a.cursor>re,re=a.cursor}while(t&&!ce);T&&Ke(),ve()}catch(e){C("order notifications",e.message)}finally{Ce=!1}}}async function Te(){try{const e=await fetch(`${b}/chat/start`,{method:"POST",headers:ue(),body:JSON.stringify({guest_id:h,channel:"widget",org_id:r.orgId})}),t=await e.json();if(!e.ok||!t.conversation_id)throw new Error(`HTTP ${e.status}`);I=t.conversation_id,x=ae(t.status),X=x!=="ai_handling",He(I,E);const n=c("welcome-section");return n&&(n.style.display="none"),t.is_new&&t.greeting_message&&t.greeting_message.trim()&&B("ai",t.greeting_message,new Date().toISOString(),!0),Ne(),Z(),!0}catch{return z("Xin lỗi, không thể kết nối. Vui lòng thử lại sau."),!1}}function Ne(){if(I&&!(k&&(k.readyState===WebSocket.OPEN||k.readyState===WebSocket.CONNECTING)))try{M&&(clearInterval(M),M=null);try{k&&k.close()}catch{}k=null;const e=`${v}/chat/ws/${I}`;k=new WebSocket(e),k.onopen=()=>{M=setInterval(()=>{try{k&&k.readyState===WebSocket.OPEN&&k.send(JSON.stringify({type:"ping"}))}catch{}},25e3)},k.onmessage=t=>{try{const n=JSON.parse(t.data);Rt(n)}catch(n){console.warn("[widget-ws] onmessage parse/handle",n)}},k.onclose=()=>{M&&(clearInterval(M),M=null),k=null,I&&T&&setTimeout(Ne,3e3)},k.onerror=()=>{}}catch{}}function Rt(e){switch(e.type){case"connected":case"pong":break;case"new_message":if(!e.message||typeof e.message!="object"||e.message.metadata?.type==="storefront_event"||e.message.sender==="customer")break;if(e.message.metadata&&e.message.metadata.type==="staff_assignment"){const a=e.message.metadata.staff_name;O=e.message.metadata.staff_id,F=a,le=new Date(e.message.created_at).getTime(),j=null,Me(e.message.content,a,e.message.created_at),x="staff_handling",Z(),U(a),N()}else if(e.message.sender==="staff")j=new Date(e.message.created_at).getTime(),B(e.message.sender,e.message.content,e.message.created_at);else{if(H()&&e.message.sender==="ai")break;const a=e.message.id||e.message.message_id;if(ne||a&&De.has(a))break;B(e.message.sender,e.message.content,e.message.created_at)}T||(K++,ve());break;case"staff_assigned":x="staff_handling",Z();const t=e.staff_name||e.message&&e.message.metadata&&e.message.metadata.staff_name;O=e.message&&e.message.metadata&&e.message.metadata.staff_id,F=t,j=null,Me(e.message&&e.message.content||"",t,e.message&&e.message.created_at),U(t),N(),T||(K++,ve()),T&&Ye();break;case"status_change":x=ae(e.status||x),X=x!=="ai_handling",Z(),U(e.staff_name),N(),e.message&&(!((e.message||"").trim()===be)||!O)&&z(e.message);break}}function Xe(e){if(typeof e?.url!="string"||typeof e.label!="string")return null;try{const t=new URL(e.url,window.location.origin);if(t.origin!==window.location.origin||!["http:","https:"].includes(t.protocol))return null;const n=document.createElement("a");return n.href=t.href,n.textContent=e.label,n.addEventListener("click",we),n}catch{return null}}function Ut(e,t){const n=new Set;if(!Array.isArray(t?.items)||!t.items.length||t.items.some(u=>typeof u?.title!="string"||!Array.isArray(u.details)))return n;const a=document.createElement("div");a.className="commerce-list-block";function i(u){if(typeof u!="string"||!u.trim())return;const d=document.createElement("p");d.textContent=u,a.append(d)}i(t.intro);const o=document.createElement(t.numbered?"ol":"ul");o.className="commerce-list",t.numbered||o.classList.add("commerce-list-plain");for(const u of t.items){const d=document.createElement("li"),g=document.createElement("strong");g.className="commerce-list-title",g.textContent=u.title,d.append(g);for(const p of u.details){if(typeof p!="string"||!p.trim())continue;const _=document.createElement("span");_.className="commerce-list-detail",_.textContent=p,d.append(_)}const y=Xe(u.link);y&&(y.className="commerce-list-link",d.append(y),n.add(y.href)),o.append(d)}return a.append(o),i(t.footer),e.replaceChildren(a),n}function Ze(e,t=!0){const n=c("chatbot-messages"),a=t&&G(n),o=B(e.sender,e.content,e.created_at,t,!0,!1)?.querySelector(".bubble");if(!o)return;const u=Ut(o,e.presentation);if(o.closest(".message")?.parentElement?.querySelector(".commerce-actions")?.remove(),e===R.at(-1)&&!H()&&Array.isArray(e.actions)&&e.actions.length){const d=document.createElement("div");d.className="commerce-actions";for(const g of e.actions){if(typeof g.label!="string"||typeof g.message!="string")continue;const y=document.createElement("button");y.type="button",y.textContent=g.label,y.addEventListener("click",async()=>{if(!d.isConnected||he||H())return;const p=d.querySelectorAll("button");p.forEach(_=>{_.disabled=!0});try{await pe(g.message)}finally{d.isConnected?p.forEach(_=>{_.disabled=!1}):c("chatbot-input")?.focus({preventScroll:!0})}}),d.append(y)}d.childElementCount&&o.append(d)}for(const d of e.links||(e.link?[e.link]:[])){const g=Xe(d);g&&!u.has(g.href)&&o.append(document.createElement("br"),g)}if(e.qr){const d=new URL(e.qr,window.location.origin);if(d.origin===window.location.origin){const g=document.createElement("img");g.src=d.href,g.alt="Mã QR thanh toán mô phỏng",g.addEventListener("error",()=>g.remove(),{once:!0}),o.append(g)}}a&&Y(n)}async function Dt(){if(!(!r.commerceHistoryEndpoint||!E))try{const e=new URL(r.commerceHistoryEndpoint,window.location.origin);if(e.origin!==window.location.origin)return;e.searchParams.set("scope",E);const t=await fetch(e,{credentials:"same-origin"});if(!t.ok)return;const{messages:n}=await t.json();if(!Array.isArray(n))return;R=n.map(a=>({...a,local:!0}))}catch(e){C("restoreCommerceHistory: lỗi",e.message)}}async function Vt(e){if(!r.commerceEndpoint)return!1;const t=new URL(r.commerceEndpoint,window.location.origin);if(t.origin!==window.location.origin)throw new Error("Địa chỉ cửa hàng không hợp lệ.");const n=await fetch(t,{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json"},body:JSON.stringify({content:e,scope:E,guest_id:h,conversation_id:I})}),a=await n.json();if(!n.ok)throw new Error(a.error||"Cửa hàng gặp lỗi. Vui lòng thử lại.");if(a.handler==="staff")return x="staff_handling",Z(),U(),!1;if(!a.handled)return!1;const i=new Date().toISOString(),o=[{local:!0,sender:"customer",content:e,created_at:i},{local:!0,sender:"ai",content:a.text,link:a.link,links:a.links,presentation:a.presentation,qr:a.qr,actions:a.actions,created_at:i}];for(const u of o)R.push(u),Ze(u);return J++,N(),!0}async function pe(e){const t=c("chatbot-input");if(!t)return;const n=(e??t.value??"").trim();if(!(!n||he||e&&H())){if(r.commerceEndpoint&&!H()){he=!0;try{if(await oe,!I&&r.commerceHistoryEndpoint&&await Te(),h||(h=Be(),Pe(h,E)),!H()&&await Vt(n)){!e&&t.value.trim()===n&&(t.value=""),ie(t);return}}catch(a){z(a.message||"Không kết nối được với cửa hàng. Vui lòng thử lại.");return}finally{he=!1}}if(e){z("Lựa chọn này không còn khả dụng. Vui lòng tiếp tục phiên đặt hàng hiện tại.");return}if(await oe,!(!I&&!await Te())){if(t.value="",ie(t),B("customer",n),J++,N(),H()){await Gt(n);return}if(x==="ai_handling")await Qe(n);else{tt();try{const i=await(await fetch(`${b}/chat/message`,{method:"POST",headers:ue(),body:JSON.stringify({guest_id:h,content:n,org_id:r.orgId})})).json();fe(),x=ae(i.conversation_status||x),X=x!=="ai_handling",Z(),U(),i.message&&i.message.sender!=="customer"&&B(i.message.sender,i.message.content,i.message.created_at),i.escalated&&!O&&z(be)}catch{fe(),z("Xin lỗi, có lỗi xảy ra. Vui lòng thử lại.")}}}}}async function Gt(e){if(x==="ai_handling"){const t=await Ve("staff");if(!t||t.success===!1)return}await Qe(e,{widget_handler_mode:"staff",language:r.language||"vi"}),N()}async function Qe(e,t){const n=c("chatbot-messages");if(!n)return;const a=t&&typeof t=="object"&&!Array.isArray(t)?t:{};let i=null,o=null,u="";a.widget_handler_mode!=="staff"&&tt();try{const d=await fetch(`${b}/chat/message-stream`,{method:"POST",headers:ue(),body:JSON.stringify({guest_id:h,content:e,org_id:r.orgId,...a})});if(!d.ok)throw new Error("Stream request failed");const g=d.body.getReader(),y=new TextDecoder;for(;;){const{done:p,value:_}=await g.read();if(p)break;const Q=y.decode(_,{stream:!0}).split(`
`);for(const ot of Q)if(ot.startsWith("data: "))try{const L=JSON.parse(ot.slice(6)),en=G(n);if(fe(),H()&&["content","info","error"].includes(L.type))continue;if(L.type==="debounced"){ne=!1;return}if(!i&&["content","error","info"].includes(L.type)&&(i=document.createElement("div"),i.className="message ai",i.innerHTML='<span class="sender-label">AI Assistant</span><div class="bubble streaming-bubble"></div>',n.appendChild(i),o=i.querySelector(".bubble")),L.type==="content")ne=!0,u+=L.text,o.innerHTML=ze(u);else if(L.type==="done"){if(ne=!1,L.message_id&&De.add(L.message_id),!i)return;o.classList.remove("streaming-bubble");const Oe=document.createElement("span");Oe.className="time",Oe.textContent=ge(new Date().toISOString()),i.append(Oe)}else L.type==="error"?(ne=!1,o.textContent=L.text||"Có lỗi xảy ra."):L.type==="info"&&(o.textContent=L.text);en&&Y(n)}catch{}}fe()}catch{if(fe(),ne=!1,H()){z("Chưa gửi được tin nhắn đến nhân viên. Vui lòng thử lại.");return}if(o)o.textContent="Xin lỗi, có lỗi xảy ra. Vui lòng thử lại.";else if(n){const g=document.createElement("div");g.className="message ai",g.innerHTML='<span class="sender-label">AI Assistant</span><div class="bubble">Xin lỗi, có lỗi xảy ra. Vui lòng thử lại.</div>',n.appendChild(g)}}}function Yt(e){const t=c("chatbot-input");t&&(t.value=e),pe()}function et(e){if(!e||typeof e!="string")return!1;const t=e.toLowerCase();return t.includes("fbcdn.net")||t.includes("cloudinary.com")?!0:/\.(jpg|jpeg|png|gif|webp|bmp)(\?|#|$)/i.test(e)}function Kt(e){if(!e||typeof e!="string")return[];const t=[],n=u=>{const d=(u||"").trim();!d||t.includes(d)||/^https:\/\//i.test(d)&&et(d)&&t.push(d)};let a;const i=/https?:\/\/[^\s]+\.fbcdn\.net[^\s]*/gi;for(;(a=i.exec(e))!==null;)n(a[0]);const o=/https?:\/\/res\.cloudinary\.com\/[^\s)]+/gi;for(;(a=o.exec(e))!==null;)n(a[0]);return t}function Ft(e){let t=e;return t=t.replace(/!\[[^\]]*\]\([^)]+\)/g,""),t=t.replace(/https?:\/\/[^\s]+\.fbcdn\.net[^\s]*/gi,""),t=t.replace(/https?:\/\/res\.cloudinary\.com\/[^\s)]+/gi,""),t=t.replace(/https?:\/\/[^\s]+\.(jpg|jpeg|png|gif|webp|bmp)(\?[^\s]*)?/gi,""),t.replace(/[ \t]{2,}/g," ").replace(/\n{3,}/g,`

`).trim()}function Jt(e){if(!e||typeof e!="string")return"";const t=e.split(`
`),n=[];for(let i=0;i<t.length;i++){const o=t[i],u=o.trim(),d=u.match(/^\[[^\]]+\]\s+(https?:\/\/\S+)/i);d&&et(d[1])||/^https?:\/\/[^\s]*\.fbcdn\.net[^\s]*$/i.test(u)||n.push(o)}let a=n.join(`
`).trim();return a=a.replace(/!\[[^\]]*\]\([^)]+\)/g,"").trim(),a=Ft(a),a}function Xt(e){const t=e!=null?String(e):"",n=Kt(t),a=Jt(t),i=[];for(let o=0;o<n.length;o++)i.push('<img src="'+A(n[o])+'" alt="" class="widget-inline-img" loading="lazy" referrerpolicy="no-referrer" />');return a&&i.push('<span class="widget-customer-text">'+A(a).replace(/\n/g,"<br/>")+"</span>"),i.length?i.join(""):A(t)}function B(e,t,n,a=!0,i=!1,o=a){const u=c("chatbot-messages"),d=c("welcome-section");if(!u)return;const g=o&&G(u);d&&(d.style.display="none");const y=document.createElement("div");y.className=`message ${e}`,a||(y.style.animation="none");let p="";e==="ai"?p='<span class="sender-label">AI Assistant</span>':e==="staff"&&(p='<span class="sender-label">Nhân viên hỗ trợ</span>');const _=ge(n||new Date().toISOString()),ke=e==="ai";let Q;return i?Q=A(t).replace(/\n/g,"<br>"):ke?Q=ze(t):e==="customer"?Q=Xt(t):Q=A(t),y.innerHTML=`${p}<div class="bubble">${Q}</div><span class="time">${_}</span>`,u.appendChild(y),g&&Y(u),y}function Zt(){const e=c("chatbot-messages");e&&e.querySelectorAll(".message.system").forEach(t=>{const n=t.querySelector(".bubble");n&&n.textContent.trim()===be&&t.remove()})}function Me(e,t,n,a=!0){const i=c("chatbot-messages"),o=a&&G(i);Zt();const u=c("welcome-section");if(!i)return;u&&(u.style.display="none");const d=document.createElement("div");d.className="staff-assignment-card";const g=ge(n||new Date().toISOString()),y=t||"Nhân viên hỗ trợ",p='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="8" r="5"/></svg>',_='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>',ke='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>';d.innerHTML=`
      <div class="staff-header">
        <div class="staff-avatar">${p}</div>
        <div class="staff-info">
          <div class="staff-title">${_} Nhân viên hỗ trợ đã được gán</div>
          <div class="staff-name">${A(y)}</div>
        </div>
      </div>
      ${e?`<div class="staff-message">${A(e)}</div>`:""}
      <div class="staff-time">${ke} ${g}</div>
    `,i.appendChild(d),o&&Y(i)}function z(e){B("system",e)}function tt(){if(Ee)return;Ee=!0;const e=c("chatbot-messages");if(!e)return;const t=G(e),n=document.createElement("div");n.className="message bot",n.id="typing-indicator";const a=document.createElement("div");a.className="typing-indicator",a.innerHTML="<span></span><span></span><span></span>",n.appendChild(a),e.appendChild(n),t&&Y(e)}function fe(){const e=c("typing-indicator");e&&e.remove(),Ee=!1}let q=null;function U(e){e&&(q=e);const t=c("avatar-status"),n=c("status-text"),a=c("status-banner"),i=c("banner-text"),o=(r.language||"vi")==="en";if(!(!t||!a))switch(t.className="avatar-status",a.className="status-banner",n&&n.classList.remove("status-online-label","status-muted"),x){case"ai_handling":n&&(n.textContent=o?"ONLINE":"TRỰC TUYẾN",n.classList.add("status-online-label")),a.classList.remove("show"),q=null;break;case"needs_staff":t.classList.add("waiting"),n&&(n.textContent=o?"Waiting for staff":"Đang chờ nhân viên",n.classList.add("status-muted")),a.classList.add("show","waiting"),i&&(i.textContent=o?"In queue for an agent...":"Đang xếp hàng chờ nhân viên hỗ trợ..."),q=null;break;case"staff_handling":t.classList.add("staff"),n&&(n.textContent=q?o?`Chat with ${q}`:`Đang chat với ${q}`:o?"Speaking with staff":"Đang chat với nhân viên",n.classList.add("status-muted")),i&&(i.textContent=q?o?`${q} is helping you`:`${q} đang hỗ trợ bạn`:o?"A team member is helping you":"Nhân viên đang hỗ trợ bạn"),a.classList.add("show","staff");break;case"resolved":case"closed":t.classList.add("offline"),n&&(n.textContent=o?"Conversation ended":"Cuộc hội thoại đã kết thúc",n.classList.add("status-muted")),a.classList.add("show"),i&&(i.textContent=o?"Thank you for chatting with us!":"Cảm ơn bạn đã sử dụng dịch vụ!"),q=null;break}}function ve(){const e=c("notification-badge");e&&(K>0?(e.textContent=K>9?"9+":String(K),e.classList.add("show")):e.classList.remove("show"))}function ge(e){return new Date(e).toLocaleTimeString("vi-VN",{hour:"2-digit",minute:"2-digit"})}function ie(e){if(!e)return;if(!(e.value||"").trim()){e.style.removeProperty("height"),e.style.overflowY="hidden";return}e.style.overflowY="auto",e.style.height="auto",e.style.height=Math.min(e.scrollHeight,120)+"px"}function nt(e){e.key==="Enter"&&!e.shiftKey&&(e.preventDefault(),pe())}function at(e){const t=e.target&&e.target.closest&&e.target.closest("[data-action]");if(!t)return;const n=t.getAttribute("data-action");if(n==="toggle")zt();else if(n==="send")pe();else if(n==="set-handler"){const a=t.getAttribute("data-value");(a==="ai"||a==="staff")&&Et(a)}else if(n==="quick"){const a=t.getAttribute("data-message");a&&Yt(a)}}Bt().catch(()=>{}),xe(St()==="staff"?"staff":"ai",!1),N(),s.addEventListener("click",at);const me=c("chatbot-input");me&&(me.addEventListener("keydown",nt),me.addEventListener("input",function(e){ie(this),Ht(e)}),me.addEventListener("blur",function(){setTimeout(ye,200)}),ie(me));function Qt(){ce=!0,clearInterval(Ue),T=!1,Le(),s.removeEventListener("click",at);const e=c("chatbot-input");if(e&&e.removeEventListener("keydown",nt),M&&(clearInterval(M),M=null),k){try{k.close()}catch{}k=null}typeof m=="function"&&m(),typeof f=="function"&&f()}return{open:Ae,close:we,destroy:Qt}}function ht(s,r=""){const m=(s.position==="left"?"left":"right")==="left"?"left":"right",c="24px";return`
:root, .chat-widget-inner {
  --primary: #16546b;
  --primary-hover: #113f50;
  --primary-muted: #e4f0f3;
  --primary-border: #c7dce3;
  --gray-50: #f4f6f7;
  --gray-100: #f1f5f9;
  --gray-200: #d7dee2;
  --gray-300: #cbd5e1;
  --gray-400: #94a3b8;
  --gray-500: #5a6b77;
  --gray-600: #475569;
  --gray-700: #334155;
  --gray-800: #1e293b;
  --gray-900: #17242c;
  --widget-font: ${(r?`${r.replace(/\/$/,"")}/fonts/BeVietnam-Regular.ttf`:"")?"'BeVietnam', sans-serif":"sans-serif"};
  /* Message bubble colors — overridden at runtime by applyThemeStyles() */
  --bubble-ai-bg: #ffffff;
  --bubble-ai-text: #1e293b;
  --bubble-customer-bg: var(--primary);
  --bubble-customer-text: #ffffff;
  --bubble-staff-bg: #eff6ff;
  --bubble-staff-text: #1e40af;
}
.chat-widget-inner {
  font-family: var(--widget-font);
}
.chat-widget-inner * { box-sizing: border-box; margin: 0; padding: 0; }

.chatbot-proactive-teaser {
  position: fixed; bottom: 96px; ${m}: ${c};
  max-width: min(320px, calc(100vw - 120px));
  padding: 10px 12px; border-radius: 14px 14px 4px 14px;
  background: #fff; color: var(--gray-700); font-size: 13px; line-height: 1.35;
  border: 1px solid var(--gray-200); box-shadow: 0 10px 30px rgba(15, 23, 42, 0.14);
  z-index: 9997;
}
.chatbot-proactive-teaser::after {
  content: ''; position: absolute; bottom: -7px; ${m}: 18px;
  width: 12px; height: 12px; background: #fff;
  border-right: 1px solid var(--gray-200); border-bottom: 1px solid var(--gray-200);
  transform: rotate(45deg);
}

#chatbot-widget-button {
  position: fixed; bottom: 24px; ${m}: ${c};
  width: 60px; height: 60px; border-radius: 50%;
  background: var(--primary); border: none; cursor: pointer;
  box-shadow: 0 4px 14px rgba(30,58,95,0.3);
  display: flex; align-items: center; justify-content: center; font-size: 24px;
  transition: all 0.3s cubic-bezier(0.4,0,0.2,1); z-index: 9998;
}
#chatbot-widget-button:hover {
  background: var(--primary-hover);
  box-shadow: 0 6px 20px rgba(30,58,95,0.35);
}
#chatbot-widget-button.open {
  background: var(--primary-hover);
  box-shadow: 0 4px 14px rgba(21,42,69,0.4);
}
#chatbot-widget-button .lucide-icon { display: inline-flex; align-items: center; justify-content: center; color: white; }
#chatbot-widget-button .lucide-icon svg { width: 28px; height: 28px; }
.chat-widget-inner .lucide-icon { display: inline-flex; align-items: center; justify-content: center; }
.chat-widget-inner .lucide-icon svg { flex-shrink: 0; }
.lucide-icon-sm svg { width: 20px; height: 20px; }
.lucide-icon-xs svg { width: 16px; height: 16px; }
.chatbot-header .avatar .lucide-icon svg { width: 28px; height: 28px; color: white; }
.chatbot-header .close-btn .lucide-icon svg { width: 18px; height: 18px; color: white; }

.staff-waiting-panel {
  display: none; padding: 12px 16px; background: var(--gray-50);
  border-bottom: 1px solid var(--gray-200);
}
.staff-waiting-panel.show { display: block; }
.staff-waiting-inner {
  display: flex; align-items: flex-start; gap: 12px;
  padding: 12px 14px; background: white; border-radius: 14px;
  border: 1px solid var(--primary-border); box-shadow: 0 2px 8px rgba(30,58,95,0.08);
}
.staff-waiting-pulse {
  color: var(--primary); flex-shrink: 0;
  animation: cw-wait-pulse 1.8s ease-in-out infinite;
}
@keyframes cw-wait-pulse { 0%,100%{ opacity: 1; transform: scale(1);} 50%{ opacity: 0.65; transform: scale(0.96);} }
.staff-waiting-text { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.staff-waiting-text strong { font-size: 14px; font-weight: 700; color: var(--gray-800); }
.staff-waiting-text span { font-size: 12px; color: var(--gray-600); line-height: 1.4; }

.notification-badge {
  position: absolute; top: -4px; right: -4px;
  width: 20px; height: 20px; background: #f56565; border-radius: 50%;
  display: none; align-items: center; justify-content: center;
  font-size: 11px; font-weight: 600; color: white; border: 2px solid white;
}
.notification-badge.show { display: flex; }

#chatbot-widget-container {
  position: fixed; bottom: 96px; ${m}: ${c};
  width: 400px; max-width: calc(100vw - 48px); height: 600px; max-height: 85vh;
  background: white; border-radius: 20px;
  box-shadow: 0 12px 48px rgba(0,0,0,0.15);
  display: none; flex-direction: column; overflow: hidden; z-index: 9999;
  animation: cw-slideUp 0.3s cubic-bezier(0.4,0,0.2,1);
}
#chatbot-widget-container.open { display: flex; }
@keyframes cw-slideUp {
  from { opacity: 0; transform: translateY(24px) scale(0.96); }
  to { opacity: 1; transform: translateY(0) scale(1); }
}

.chatbot-header {
  background: var(--primary); color: white; padding: 16px 18px;
  display: flex; align-items: center; justify-content: space-between; gap: 12px; position: relative;
  flex-shrink: 0;
}
.chatbot-header .header-brand {
  display: flex; align-items: center; gap: 12px; min-width: 0; flex: 1;
}
.chatbot-header .avatar-wrap {
  position: relative; flex-shrink: 0;
}
.chatbot-header .avatar {
  width: 44px; height: 44px; border-radius: 50%;
  background: rgba(255,255,255,0.15); backdrop-filter: blur(8px);
  display: flex; align-items: center; justify-content: center; font-size: 22px;
  border: 2px solid rgba(255,255,255,0.25);
}
.chatbot-header .avatar-status {
  position: absolute; bottom: 2px; right: 2px;
  width: 10px; height: 10px; border-radius: 50%;
  background: #22c55e; border: 2px solid var(--primary);
  animation: cw-pulse 2s infinite;
}
.chatbot-header .avatar-status.waiting { background: #f59e0b; }
.chatbot-header .avatar-status.staff { background: #38bdf8; animation: none; }
.chatbot-header .avatar-status.offline { background: var(--gray-400); animation: none; }
.chatbot-header .info { flex: 1; min-width: 0; }
.chatbot-header .info h3 { font-size: 16px; font-weight: 700; margin-bottom: 2px; letter-spacing: -0.02em; }
.chatbot-header .status { display: flex; align-items: center; gap: 6px; font-size: 11px; font-weight: 600; letter-spacing: 0.06em; }
.chatbot-header .status-online-label { color: #86efac; }
.chatbot-header .status-muted { color: rgba(255,255,255,0.85); font-weight: 500; letter-spacing: 0; }
@keyframes cw-pulse { 0%,100%{opacity:1} 50%{opacity:0.6} }
@keyframes cw-blink { 0%,100%{opacity:1} 50%{opacity:0.35} }
.chatbot-header .header-actions {
  display: flex; align-items: center; gap: 8px; flex-shrink: 0;
}
.handler-mode-toggle {
  display: inline-flex; background: rgba(0,0,0,0.2);
  border-radius: 10px; padding: 3px; gap: 2px;
}
.handler-mode-btn {
  border: none; background: transparent; color: rgba(255,255,255,0.85);
  font-size: 11px; font-weight: 600; padding: 6px 10px; border-radius: 8px;
  cursor: pointer; transition: background 0.2s, color 0.2s;
  font-family: inherit;
}
.handler-mode-btn:hover { color: white; }
.handler-mode-btn.active {
  background: rgba(255,255,255,0.95); color: var(--primary);
  box-shadow: 0 1px 3px rgba(0,0,0,0.12);
}
.handler-mode-toggle.staff-option-available .handler-mode-btn[data-value="ai"] {
  border-radius: 8px 0 0 8px;
}
.handler-mode-toggle.staff-option-available .handler-mode-btn[data-value="staff"] {
  border-radius: 0 8px 8px 0;
}
.handler-mode-toggle:not(.staff-option-available) .handler-mode-btn[data-value="ai"] {
  border-radius: 8px;
}
.handler-mode-btn[hidden] {
  display: none !important;
}
.chatbot-header .header-escalate-btn {
  background: rgba(255,255,255,0.2); border: none; height: 32px; padding: 0 12px;
  border-radius: 16px; cursor: pointer; display: flex; align-items: center; justify-content: center;
  gap: 6px; font-size: 12px; font-weight: 500; color: white; transition: all 0.2s;
}
.chatbot-header .header-escalate-btn:hover:not(:disabled) { background: rgba(255,255,255,0.3); }
.chatbot-header .header-escalate-btn:disabled { opacity: 0.5; cursor: not-allowed; }
.chatbot-header .header-escalate-btn .lucide-icon-xs svg { width: 14px; height: 14px; color: white; }
.chatbot-header .close-btn {
  background: rgba(255,255,255,0.2); border: none; width: 32px; height: 32px;
  border-radius: 8px; cursor: pointer; display: flex; align-items: center; justify-content: center;
  transition: background 0.2s;
}
.chatbot-header .close-btn:hover { background: rgba(255,255,255,0.3); }
.chatbot-header .close-btn svg { width: 18px; height: 18px; color: white; }

.status-banner {
  padding: 12px 16px; background: var(--gray-100); display: none;
  align-items: center; gap: 10px; font-size: 13px; color: var(--gray-700);
  border-bottom: 1px solid var(--gray-200);
}
.status-banner.show { display: flex; }
.status-banner.waiting {
  background: var(--primary-muted); color: var(--primary-hover);
  border-bottom-color: var(--primary-border);
}
.status-banner.staff {
  background: var(--primary-muted); color: var(--primary-hover);
  border-bottom-color: var(--primary-border);
}
.status-banner svg { width: 18px; height: 18px; flex-shrink: 0; }

.chatbot-messages {
  flex: 1; min-height: 0; padding: 20px; overflow-y: auto; background: var(--gray-50);
  scroll-behavior: auto;
}
.chatbot-messages::-webkit-scrollbar { width: 6px; }
.chatbot-messages::-webkit-scrollbar-track { background: transparent; }
.chatbot-messages::-webkit-scrollbar-thumb { background: var(--gray-300); border-radius: 3px; }

.message { margin-bottom: 16px; display: flex; flex-direction: column; animation: cw-fadeIn 0.3s; }
@keyframes cw-fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}
.message.bot, .message.ai, .message.staff, .message.system { align-items: flex-start; }
.message.user, .message.customer { align-items: flex-end; }
.message .sender-label { font-size: 11px; color: var(--gray-500); margin-bottom: 4px; display: flex; align-items: center; gap: 4px; }
.message .sender-label svg { width: 12px; height: 12px; }
.bubble {
  max-width: 80%; padding: 12px 16px; border-radius: 16px; line-height: 1.5; font-size: 14px;
  word-wrap: break-word; box-shadow: 0 1px 2px rgba(0,0,0,0.05);
}
.message.bot .bubble, .message.ai .bubble {
  background: var(--bubble-ai-bg); color: var(--bubble-ai-text); border-bottom-left-radius: 4px;
}
.message.staff .bubble {
  background: var(--bubble-staff-bg); color: var(--bubble-staff-text);
  border: 1px solid var(--primary-border); border-bottom-left-radius: 4px;
}
.message.user .bubble, .message.customer .bubble {
  background: var(--bubble-customer-bg); color: var(--bubble-customer-text); border-bottom-right-radius: 4px;
}
.message.system .bubble {
  background: var(--primary-muted); color: var(--gray-700); font-size: 13px; font-style: italic;
  border-radius: 12px; border: 1px solid var(--primary-border);
}

/* Staff assignment card */
.staff-assignment-card {
  background: var(--primary-muted);
  border: 1px solid var(--primary-border);
  border-radius: 16px;
  padding: 16px;
  margin-bottom: 16px;
  animation: cw-fadeIn 0.3s;
  box-shadow: 0 2px 8px rgba(30, 58, 95, 0.08);
}
.staff-assignment-card .staff-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}
.staff-assignment-card .staff-avatar {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: var(--primary);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 2px 8px rgba(99, 102, 241, 0.3);
}
.staff-assignment-card .staff-avatar svg {
  width: 22px;
  height: 22px;
  color: white;
}
.staff-assignment-card .staff-info {
  flex: 1;
  min-width: 0;
}
.staff-assignment-card .staff-title {
  font-size: 12px;
  color: var(--primary);
  font-weight: 500;
  margin-bottom: 2px;
  display: flex;
  align-items: center;
  gap: 6px;
}
.staff-assignment-card .staff-title svg {
  width: 14px;
  height: 14px;
}
.staff-assignment-card .staff-name {
  font-size: 15px;
  font-weight: 600;
  color: var(--gray-800);
  line-height: 1.3;
}
.staff-assignment-card .staff-message {
  font-size: 14px;
  color: var(--gray-700);
  line-height: 1.5;
  padding: 10px 12px;
  background: white;
  border-radius: 10px;
  margin-bottom: 8px;
  border: 1px solid var(--gray-200);
}
.staff-assignment-card .staff-time {
  font-size: 11px;
  color: var(--gray-500);
  display: flex;
  align-items: center;
  gap: 4px;
}
.staff-assignment-card .staff-time svg {
  width: 12px;
  height: 12px;
}
.message .time { font-size: 10px; color: var(--gray-400); margin-top: 4px; }

/* Markdown formatting inside bubbles */
.bubble strong { font-weight: 600; }
.bubble em { font-style: italic; }
.bubble ul, .bubble ol { padding-left: 20px; margin: 8px 0; }
.bubble li { margin: 4px 0; }
.bubble p { margin: 0 0 8px 0; }
.bubble p:last-child { margin-bottom: 0; }
.bubble a { color: var(--primary); text-decoration: underline; }
.commerce-list-block { display: grid; gap: 8px; overflow-wrap: anywhere; }
.commerce-list-block p { margin: 0; white-space: pre-line; }
.bubble .commerce-list { margin: 0; padding-inline-start: 1.5em; }
.bubble ol.commerce-list { list-style: decimal; }
.bubble .commerce-list-plain { list-style: none; padding-inline-start: 0; }
.bubble .commerce-list li { margin: 0; padding: 8px 0; border-top: 1px solid var(--gray-200); }
.bubble .commerce-list li:last-child { padding-bottom: 4px; }
.commerce-list li::marker { font-weight: 600; }
.commerce-list-title, .commerce-list-detail { display: block; }
.commerce-list-detail { margin-top: 2px; font-variant-numeric: tabular-nums; }
.bubble .commerce-list-link {
  display: inline-flex; min-height: 32px; align-items: center;
  font-weight: 500; text-underline-offset: 3px;
}
.commerce-list-link:focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; border-radius: 2px; }
.commerce-actions { display: grid; gap: 6px; margin-top: 10px; }
.commerce-actions button {
  min-height: 44px; padding: 6px 9px; border: 1px solid var(--primary);
  border-radius: 8px; color: var(--primary); background: transparent;
  font: inherit; font-weight: 600; text-align: left; cursor: pointer;
}
.commerce-actions button:focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
.commerce-actions button:disabled { opacity: 0.55; cursor: wait; }
.bubble code {
  background: var(--gray-100); padding: 2px 6px; border-radius: 4px;
  font-family: monospace; font-size: 13px;
}
.bubble pre {
  background: var(--gray-100); padding: 12px; border-radius: 8px;
  overflow-x: auto; margin: 8px 0; font-size: 13px;
}
.bubble pre code { background: transparent; padding: 0; }

/* Images inside bubbles (markdown product images) */
.bubble img {
  max-width: 100%;
  height: auto;
  border-radius: 8px;
  margin: 6px 0;
  display: inline-block;
  vertical-align: top;
  cursor: pointer;
  transition: opacity 0.2s;
}
.bubble img:hover { opacity: 0.9; }
.bubble p img {
  max-width: 140px;
  max-height: 140px;
  object-fit: cover;
  border-radius: 8px;
  margin: 4px 4px 4px 0;
}

/* Streaming animation */
.streaming-bubble::after {
  content: '▋';
  display: inline-block;
  animation: cw-cursor-blink 0.7s infinite;
  color: var(--primary);
}
@keyframes cw-cursor-blink { 0%,100%{opacity:1} 50%{opacity:0} }

.typing-indicator {
  display: flex; gap: 5px; padding: 14px 18px; background: white; border-radius: 16px;
  width: fit-content; box-shadow: 0 1px 2px rgba(0,0,0,0.05);
}
.typing-indicator span {
  width: 8px; height: 8px; border-radius: 50%; background: var(--primary);
  animation: cw-typing 1.4s infinite;
}
.typing-indicator span:nth-child(2) { animation-delay: 0.2s; }
.typing-indicator span:nth-child(3) { animation-delay: 0.4s; }
@keyframes cw-typing { 0%,60%,100%{transform:translateY(0);opacity:0.4} 30%{transform:translateY(-8px);opacity:1} }

.quick-actions {
  padding: 12px 16px; background: white; border-top: 1px solid var(--gray-100);
  display: none; gap: 8px; flex-wrap: wrap;
}
.quick-actions.show { display: flex; }
.quick-action-btn {
  padding: 8px 14px; border: 1px solid var(--gray-200); border-radius: 20px;
  background: white; color: var(--gray-700); font-size: 13px; cursor: pointer; transition: all 0.2s;
}
.quick-action-btn:hover { background: var(--gray-50); border-color: var(--primary); color: var(--primary); }

.chatbot-input {
  padding: 16px; border-top: 1px solid var(--gray-200); background: white;
  display: flex; gap: 12px; align-items: flex-end;
}
.chatbot-input .input-wrapper { flex: 1; position: relative; }
.chatbot-input textarea {
  width: 100%; box-sizing: border-box;
  padding: 12px 16px; border: 1px solid var(--gray-200); border-radius: 22px;
  font-size: 14px; font-family: inherit; outline: none;
  resize: none; max-height: 120px; min-height: 56px;
  line-height: 1.4;
  overflow-x: hidden; overflow-y: hidden;
  word-wrap: break-word; overflow-wrap: break-word; white-space: pre-wrap;
  transition: border-color 0.2s, box-shadow 0.2s;
  scrollbar-width: thin; scrollbar-color: transparent transparent;
  vertical-align: top;
  -webkit-appearance: none; appearance: none;
}
.chatbot-input textarea:not(:placeholder-shown) {
  overflow-y: auto;
}
.chatbot-input textarea:hover { scrollbar-color: var(--gray-300) transparent; }
.chatbot-input textarea::-webkit-scrollbar { width: 4px; }
.chatbot-input textarea::-webkit-scrollbar-track { background: transparent; }
.chatbot-input textarea::-webkit-scrollbar-thumb { background: transparent; border-radius: 2px; transition: background 0.2s; }
.chatbot-input textarea:hover::-webkit-scrollbar-thumb { background: rgba(100,116,139,0.3); }
.chatbot-input textarea:focus { border-color: var(--primary); box-shadow: 0 0 0 2px rgba(30,58,95,0.15); }
.chatbot-input textarea:disabled { background: var(--gray-100); cursor: not-allowed; }
.chatbot-input textarea::placeholder {
  color: var(--gray-400);
  opacity: 1;
  line-height: 1.4;
}
.chatbot-input .actions { display: flex; gap: 8px; }
.chatbot-input button {
  width: 44px; height: 44px; border-radius: 50%; border: none; cursor: pointer;
  display: flex; align-items: center; justify-content: center; transition: all 0.2s;
}
.chatbot-input .send-btn { background: var(--primary); color: white; }
.chatbot-input .send-btn:hover:not(:disabled) {
  background: var(--primary-hover);
  box-shadow: 0 4px 12px rgba(30,58,95,0.3);
}
.chatbot-input .send-btn:disabled { opacity: 0.5; cursor: not-allowed; }
.chatbot-input .send-btn svg { width: 20px; height: 20px; }

.welcome-section { padding: 20px 16px 24px; text-align: left; background: var(--gray-50); }
.welcome-hero { text-align: center; margin-bottom: 20px; }
.welcome-bot-icon {
  width: 72px; height: 72px; margin: 0 auto 16px; border-radius: 50%;
  background: var(--primary); color: white; display: flex; align-items: center; justify-content: center;
  box-shadow: 0 8px 24px rgba(30,58,95,0.25);
}
.welcome-bot-icon svg { width: 36px; height: 36px; }
.welcome-section h4 { font-size: 22px; font-weight: 700; color: var(--gray-900); margin-bottom: 10px; }
.welcome-section .welcome-hero p { font-size: 14px; color: var(--gray-600); line-height: 1.55; margin: 0 auto; max-width: 320px; }
.welcome-suggestions-label {
  font-size: 10px; font-weight: 600; letter-spacing: 0.12em; color: var(--gray-400);
  margin-bottom: 10px; text-align: left;
}
.welcome-cards { display: flex; flex-direction: column; gap: 10px; }
.welcome-card {
  display: flex; align-items: center; gap: 12px; width: 100%;
  padding: 14px 14px 14px 12px; background: white; border: 1px solid var(--gray-200);
  border-radius: 14px; cursor: pointer; text-align: left; transition: box-shadow 0.2s, border-color 0.2s, transform 0.15s;
  font-family: inherit; box-shadow: 0 1px 3px rgba(0,0,0,0.04);
}
.welcome-card:hover {
  border-color: var(--primary-border); box-shadow: 0 4px 14px rgba(30,58,95,0.1); transform: translateY(-1px);
}
.welcome-card-icon {
  width: 44px; height: 44px; flex-shrink: 0; border-radius: 12px; background: var(--gray-100);
  display: flex; align-items: center; justify-content: center; color: var(--gray-600);
}
.welcome-card-icon svg { width: 22px; height: 22px; }
.welcome-card-body { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
.welcome-card-title { font-size: 14px; font-weight: 700; color: var(--gray-800); }
.welcome-card-sub { font-size: 12px; color: var(--gray-500); line-height: 1.35; }
.welcome-card-chevron { flex-shrink: 0; color: var(--gray-300); display: flex; align-items: center; }
.welcome-card-chevron svg { width: 18px; height: 18px; }

.chat-widget-inner :focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
@media (prefers-reduced-motion: reduce) {
  .chat-widget-inner *, .chat-widget-inner *::before, .chat-widget-inner *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}

@media (max-width: 480px) {
  .chatbot-input { padding-bottom: max(12px, env(safe-area-inset-bottom)); }
  #chatbot-widget-container { width: 100%; height: 100dvh; bottom: 0; left: 0; right: 0; border-radius: 0; }
  #chatbot-widget-button { bottom: 16px; }
  .chatbot-proactive-teaser { bottom: 84px; ${m}: 16px; max-width: calc(100vw - 88px); }
}
`.trim()}const $={messageCircle:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/></svg>',x:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>',send:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/></svg>',clock:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',bot:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 8V4H8"/><rect width="16" height="12" x="4" y="8" rx="2"/><path d="M2 14h2"/><path d="M20 14h2"/><path d="M15 13v2"/><path d="M9 13v2"/></svg>',package:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m7.5 4.27 9 5.15"/><path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/></svg>',box:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/></svg>',headset:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 11h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-5Zm0 0a9 9 0 1 1 18 0"/><path d="M21 11v5a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3Z"/></svg>',chevron:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg>'};function xt(s){const l=(s.language||"vi")==="en"?{welcome:"Hello!",introPrefix:"I'm a virtual assistant from ",introSuffix:". I can help you explore products and get answers right away.",suggestionsLabel:"SUGGESTIONS FOR YOU",card1t:"Learn about products",card1s:"Browse catalog & features",card2t:"Check stock",card2s:"See available quantity",card3t:"Live support",card3s:"Connect with our team",placeholder:"Type a message",q1:"Best sellers",q2:"Promotions",q3:"Delivery",statusOnline:"ONLINE",handlerAi:"AI",handlerStaff:"Staff",handlerGroup:"Response mode",staffWaitingTitle:"Waiting for staff",staffWaitingHint:"A team member will join the chat shortly."}:{welcome:"Xin chào!",introPrefix:"Tôi là trợ lý ảo từ ",introSuffix:". Tôi có thể giúp bạn tìm hiểu sản phẩm và giải đáp các thắc mắc ngay lập tức.",suggestionsLabel:"GỢI Ý CHO BẠN",card1t:"Tìm hiểu sản phẩm",card1s:"Xem danh mục & tính năng",card2t:"Kiểm tra tồn kho",card2s:"Số lượng khả dụng thực tế",card3t:"Hỗ trợ trực tiếp",card3s:"Kết nối với nhân viên tư vấn",placeholder:"Nhập tin nhắn",q1:"Bán chạy",q2:"Khuyến mãi",q3:"Giao hàng",statusOnline:"TRỰC TUYẾN",handlerAi:"AI",handlerStaff:"Nhân viên",handlerGroup:"Chế độ xử lý",staffWaitingTitle:"Đang chờ nhân viên hỗ trợ",staffWaitingHint:"Nhân viên sẽ phản hồi bạn trong giây lát."},f=l.placeholder;return`
<div id="chatbot-proactive-teaser" class="chatbot-proactive-teaser" hidden>
  <p id="chatbot-proactive-teaser-text"></p>
</div>
<button type="button" id="chatbot-widget-button" data-action="toggle" aria-label="Toggle chat">
  <span id="chat-icon" class="lucide-icon">${$.messageCircle}</span>
  <span id="close-icon" class="lucide-icon" style="display:none">${$.x}</span>
  <span class="notification-badge" id="notification-badge" aria-hidden="true">0</span>
</button>

<div id="chatbot-widget-container" role="dialog" aria-label="Chat" aria-hidden="true">
  <div class="chatbot-header">
    <div class="header-brand">
      <div class="avatar-wrap">
        <div class="avatar"><span class="lucide-icon">${$.bot}</span></div>
        <span class="avatar-status" id="avatar-status" aria-hidden="true"></span>
      </div>
      <div class="info">
        <h3 id="org-title">AI Assistant</h3>
        <div class="status">
          <span id="status-text" class="status-online-label">${S(l.statusOnline)}</span>
        </div>
      </div>
    </div>
    <div class="header-actions">
      <div class="handler-mode-toggle" id="handler-mode-toggle" role="group" aria-label="${P(l.handlerGroup)}">
        <button type="button" class="handler-mode-btn active" data-action="set-handler" data-value="ai" aria-pressed="true" title="AI">${S(l.handlerAi)}</button>
        <button type="button" id="handler-btn-staff" class="handler-mode-btn" data-action="set-handler" data-value="staff" aria-pressed="false" title="${P(l.handlerStaff)}" hidden>${S(l.handlerStaff)}</button>
      </div>
      <button type="button" class="close-btn" data-action="toggle" aria-label="Close"><span class="lucide-icon lucide-icon-sm">${$.x}</span></button>
    </div>
  </div>

  <div class="status-banner" id="status-banner">
    <span class="lucide-icon lucide-icon-sm">${$.clock}</span>
    <span id="banner-text">Đang kết nối với nhân viên hỗ trợ...</span>
  </div>

  <div class="staff-waiting-panel" id="staff-waiting-panel" hidden>
    <div class="staff-waiting-inner">
      <span class="lucide-icon lucide-icon-sm staff-waiting-pulse">${$.headset}</span>
      <div class="staff-waiting-text">
        <strong id="staff-waiting-title">${S(l.staffWaitingTitle)}</strong>
        <span id="staff-waiting-hint">${S(l.staffWaitingHint)}</span>
      </div>
    </div>
  </div>

  <div class="chatbot-messages" id="chatbot-messages">
    <div class="welcome-section" id="welcome-section">
      <div class="welcome-hero">
        <div class="welcome-bot-icon" aria-hidden="true">${$.bot}</div>
        <h4>${l.welcome} 👋</h4>
        <p id="welcome-intro">${S(l.introPrefix)}<span id="welcome-org-name">Demo Organization</span>${S(l.introSuffix)}</p>
      </div>
      <p class="welcome-suggestions-label">${S(l.suggestionsLabel)}</p>
      <div class="welcome-cards">
        <button type="button" class="welcome-card" data-action="quick" data-message="${P(l.card1t)}">
          <span class="welcome-card-icon">${$.package}</span>
          <span class="welcome-card-body">
            <span class="welcome-card-title">${S(l.card1t)}</span>
            <span class="welcome-card-sub">${S(l.card1s)}</span>
          </span>
          <span class="welcome-card-chevron">${$.chevron}</span>
        </button>
        <button type="button" class="welcome-card" data-action="quick" data-message="${P(l.card2t)}">
          <span class="welcome-card-icon">${$.box}</span>
          <span class="welcome-card-body">
            <span class="welcome-card-title">${S(l.card2t)}</span>
            <span class="welcome-card-sub">${S(l.card2s)}</span>
          </span>
          <span class="welcome-card-chevron">${$.chevron}</span>
        </button>
        <button type="button" class="welcome-card" data-action="quick" data-message="${P(l.card3t)}">
          <span class="welcome-card-icon">${$.headset}</span>
          <span class="welcome-card-body">
            <span class="welcome-card-title">${S(l.card3t)}</span>
            <span class="welcome-card-sub">${S(l.card3s)}</span>
          </span>
          <span class="welcome-card-chevron">${$.chevron}</span>
        </button>
      </div>
    </div>
  </div>

  <div class="quick-actions" id="quick-actions">
    <button type="button" class="quick-action-btn" data-action="quick" data-message="${P(l.q1)}">${S(l.q1)}</button>
    <button type="button" class="quick-action-btn" data-action="quick" data-message="${P(l.q2)}">${S(l.q2)}</button>
    <button type="button" class="quick-action-btn" data-action="quick" data-message="${P(l.q3)}">${S(l.q3)}</button>
  </div>

  <div class="chatbot-input">
    <div class="input-wrapper">
      <textarea id="chatbot-input" rows="1" placeholder="${P(f)}" aria-label="Message"></textarea>
    </div>
    <div class="actions">
      <button type="button" class="send-btn" data-action="send" id="send-btn" aria-label="Send"><span class="lucide-icon lucide-icon-sm">${$.send}</span></button>
    </div>
  </div>

</div>
`.trim()}function P(s){return s==null?"":String(s).replace(/&/g,"&amp;").replace(/"/g,"&quot;").replace(/</g,"&lt;").replace(/>/g,"&gt;")}function S(s){if(s==null)return"";const l=typeof document<"u"?document.createElement("div"):{innerHTML:""};return l.textContent=s,l.innerHTML||String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;")}const Se="ChatWidget",yt="#chat-widget-root";function wt(){const s=document.getElementsByTagName("script");for(let r=s.length-1;r>=0;r--){const l=s[r].src||"";if(/widget\.js|chatbot-widget\.js/.test(l))return s[r]}return typeof document<"u"?document.currentScript:null}function vt(){return!!(typeof window>"u"||window[Se]!=null||document.querySelector(yt))}function kt(s){if(document.body){s();return}document.addEventListener("DOMContentLoaded",s)}function _t(){if(vt())return;const s=wt(),r=rt(s);if(!r.orgId){typeof console<"u"&&console.warn("[ChatWidget] orgId is required. Set window.ChatWidgetConfig.orgId or data-org-id.");return}kt(()=>{try{const l=lt(!0),{root:f,mountPoint:m,injectStyles:c,destroy:b}=l,v=typeof window<"u"&&window.location&&window.location.origin?window.location.origin:s&&s.src?new URL(s.src,document.baseURI||"https://same.example").origin:"",W=v?`${v.replace(/\/$/,"")}/fonts/BeVietnam-Regular.ttf`:"";if(W&&!document.getElementById("chat-widget-font")){const h=document.createElement("style");h.id="chat-widget-font",h.textContent=`@font-face { font-family: 'BeVietnam'; src: url('${W}') format('truetype'); font-weight: normal; font-style: normal; }`,document.head.appendChild(h)}c(ht(r,v)),m.innerHTML=xt(r),document.body.appendChild(f);const C=bt(m,r,{containerDestroy:b,clearGlobal:()=>{typeof window<"u"&&(window[Se]=void 0)}}),E=dt({...C,getConfig:()=>r});typeof window<"u"&&(window[Se]=E)}catch(l){typeof console<"u"&&console.error("[ChatWidget] init error",l)}})}_t()})();
