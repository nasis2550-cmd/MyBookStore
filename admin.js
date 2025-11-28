(function(){
  let IS_OFFLINE_MODE = false;
  async function fetchJSON(url, opts){
    try{
      const r = await fetch(url, opts);
      const j = await r.json().catch(()=>({}));
      return {ok:r.ok, status:r.status, data:j};
    }catch(err){
      return {ok:false, status:0, data:{}, error: (err && err.message) ? err.message : String(err)};
    }
  }

  function el(tag, attrs={}, children=[]){
    const e = document.createElement(tag);
    Object.entries(attrs).forEach(([k,v])=>{
      if(k==='class') e.className=v; else if(k==='style') e.style.cssText=v; else e.setAttribute(k,v);
    });
    children.forEach(c=>{ if(typeof c==='string') e.innerHTML += c; else e.appendChild(c); });
    return e;
  }

  function getOfflineStores(){
    try{ return JSON.parse(localStorage.getItem('offline_stores')||'[]'); }catch(e){ return []; }
  }
  function setOfflineStores(arr){
    try{ localStorage.setItem('offline_stores', JSON.stringify(arr||[])); }catch(e){}
  }

  async function loadStores(){
    const res = await fetchJSON('/api/bookstores');
    const list = Array.isArray(res.data) ? res.data : (res.data.data || []);
    const box = document.getElementById('storesTable');
    box.innerHTML='';
    if(!res.ok){
      IS_OFFLINE_MODE = true;
      const offline = getOfflineStores();
      if(!offline.length){
        box.innerHTML = `<div class=\"muted\">โหมดออฟไลน์ — ยังไม่มีร้านที่บันทึกไว้ในเครื่อง<br>ปุ่ม \"เพิ่มร้าน\" จะบันทึกลงเครื่องและไปแสดงในหน้า Home</div>`;
        return;
      }
      renderTable(offline, box, true);
      return;
    } else {
      IS_OFFLINE_MODE = false;
    }
    if(!list.length){ box.innerHTML = '<div class=\"muted\">ยังไม่มีข้อมูลร้าน — เพิ่มด้านบน</div>'; return; }
    renderTable(list, box, false);
  }

  function renderTable(list, box, isOffline){
    const table = el('table', {style:'width:100%;border-collapse:collapse'});
    const thead = el('thead',{},[ el('tr',{},[
      el('th',{},['ID']), el('th',{},['ชื่อร้าน']), el('th',{},['หมวด']), el('th',{},['ประเภทหนังสือ']), el('th',{},['ทำเล']), el('th',{},['การจัดการ'])
    ])]);
    table.appendChild(thead);
    const tbody = el('tbody');
    list.forEach(s=>{
      const tr = el('tr',{},[
        el('td',{},[String(s.id||'-')]),
        el('td',{},[String(s.name||'')]),
        el('td',{},[String(s.category||'')]),
        el('td',{},[String(s.books||'')]),
        el('td',{},[String(s.location||'')]),
        el('td',{},[` 
          <button class=\"btn\" data-id="${s.id}" data-action="edit" data-offline="${isOffline}">แก้ไข</button>
          <button class=\"btn\" data-id="${s.id}" data-action="delete" data-offline="${isOffline}" style="background:#d9534f">ลบ</button>
        `])
      ]);
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    box.appendChild(table);
    // wire actions
    box.querySelectorAll('button[data-action="delete"]').forEach(b=>{
      b.addEventListener('click', async ()=>{
        const id = Number(b.getAttribute('data-id'));
        const off = b.getAttribute('data-offline') === 'true';
        if(!confirm('ลบร้านนี้ใช่หรือไม่?')) return;
        if(off){
          const arr = getOfflineStores().filter(x=> Number(x.id)!==id);
          setOfflineStores(arr);
          alert('ลบสำเร็จ (ออฟไลน์)');
          loadStores();
        } else {
          const res = await fetchJSON(`/api/bookstores/${id}`, {method:'DELETE'});
          if(res.ok){ alert('ลบสำเร็จ'); loadStores(); } else { alert('ลบไม่สำเร็จ'); }
        }
      });
    });
    box.querySelectorAll('button[data-action="edit"]').forEach(b=>{
      b.addEventListener('click', ()=> openEditDialog(Number(b.getAttribute('data-id')), list, b.getAttribute('data-offline')==='true'));
    });
  }

  function fillForm(s){
    document.getElementById('f_name').value = s.name||'';
    document.getElementById('f_books').value = s.books||'';
    document.getElementById('f_lat').value = s.lat ?? '';
    document.getElementById('f_lng').value = s.lng ?? '';
    document.getElementById('f_phone').value = s.phone||'';
  }

  function readForm(){
    return {
      name: document.getElementById('f_name').value.trim(),
      books: document.getElementById('f_books').value.trim(),
      lat: (()=>{ const v=parseFloat(document.getElementById('f_lat').value); return Number.isFinite(v)? v : null; })(),
      lng: (()=>{ const v=parseFloat(document.getElementById('f_lng').value); return Number.isFinite(v)? v : null; })(),
      phone: document.getElementById('f_phone').value.trim(),
      category: '', location: '', address: '', type: '', hours: '', rating: null
    };
  }

  function openEditDialog(id, list, isOffline){
    const s = list.find(x=> x.id===id);
    if(!s) return;
    fillForm(s);
    const btns = document.createElement('div');
    btns.style.marginTop='8px';
    btns.innerHTML = `<button class="btn" id="btnSaveEdit">💾 บันทึกการแก้ไข</button>`;
    document.querySelector('.paper-bg')?.appendChild(btns);
    const onSave = async ()=>{
      const payload = readForm();
      if(isOffline){
        const arr = getOfflineStores();
        const idx = arr.findIndex(x=> Number(x.id)===id);
        if(idx>=0){ arr[idx] = {...arr[idx], ...payload}; setOfflineStores(arr); alert('บันทึกสำเร็จ (ออฟไลน์)'); location.reload(); }
        else { alert('ไม่พบรายการ (ออฟไลน์)'); }
      } else {
        const res = await fetchJSON(`/api/bookstores/${id}`, {method:'PUT', headers:{'Content-Type':'application/json'}, body: JSON.stringify(payload)});
        if(res.ok){ alert('บันทึกสำเร็จ'); location.reload(); } else { alert('บันทึกล้มเหลว'); }
      }
    };
    document.getElementById('btnSaveEdit').addEventListener('click', onSave, {once:true});
  }

  async function loadInputs(){
    const res = await fetchJSON('/api/inputs');
    const arr = Array.isArray(res.data) ? res.data : (res.data.data || []);
    const box = document.getElementById('inputsBox');
    if(!res.ok){ box.innerHTML = '<div class="muted">เชื่อมต่อ API ไม่ได้ — แสดงผลไม่ได้</div>'; return; }
    if(!arr.length){ box.innerHTML = '<div class="muted">ยังไม่มีบันทึกอินพุต</div>'; return; }
    box.innerHTML = arr.slice().reverse().map(i => `
      <div style="border-bottom:1px solid rgba(0,0,0,0.08);padding:8px 0;font-size:13px">
        <strong>${i.type}</strong> · <span style="opacity:.7">${new Date(i.ts).toLocaleString('th-TH')}</span><br>
        <span style="opacity:.9">${(i.user||'ผู้ใช้')} @ ${(i.page||'')}</span><br>
        <div style="opacity:.9;word-wrap:break-word">${(i.value||'')}</div>
      </div>
    `).join('');
  }

  const Admin = {
    async autoGeocode(){
      const name = document.getElementById('f_name').value.trim();
      const query = [name].filter(Boolean).join(' ');
      if(!query){ alert('กรอกชื่อร้าน/ทำเล/ที่อยู่ อย่างน้อยหนึ่งช่องเพื่อค้นหาพิกัด'); return; }
      const btns = document.querySelectorAll('button'); btns.forEach(b=> b.disabled=true);
      try{
        // Try Google Geocoder if available
        if(window.google && google.maps && google.maps.Geocoder){
          const geocoder = new google.maps.Geocoder();
          const result = await new Promise((resolve, reject)=>{
            geocoder.geocode({ address: query, componentRestrictions:{ country:'TH' } }, (res, status)=>{
              if(status==='OK' && res && res.length){ resolve(res[0]); } else { reject(status); }
            });
          });
          const lat = result.geometry.location.lat();
          const lng = result.geometry.location.lng();
          document.getElementById('f_lat').value = lat;
          document.getElementById('f_lng').value = lng;
          alert('✅ ดึงพิกัดสำเร็จ');
          return;
        }
      }catch(e){ /* fallthrough to OSM */ }
      try{
        // Fallback: OpenStreetMap Nominatim (public)
        const url = `https://nominatim.openstreetmap.org/search?format=json&addressdetails=1&limit=1&countrycodes=th&q=${encodeURIComponent(query)}`;
        const r = await fetch(url, { headers: { 'Accept':'application/json' } });
        const j = await r.json();
        if(Array.isArray(j) && j.length){
          document.getElementById('f_lat').value = j[0].lat;
          document.getElementById('f_lng').value = j[0].lon;
          alert('✅ ดึงพิกัดสำเร็จ');
        }else{
          alert('ไม่พบพิกัดจากที่อยู่/ชื่อร้านที่ระบุ');
        }
      }catch(e){ alert('ดึงพิกัดไม่สำเร็จ'); }
      finally{ btns.forEach(b=> b.disabled=false); }
    },

    async useMyLocation(){
      if(!navigator.geolocation){ alert('เบราว์เซอร์ไม่รองรับตำแหน่งที่ตั้ง'); return; }
      const btns = document.querySelectorAll('button'); btns.forEach(b=> b.disabled=true);
      navigator.geolocation.getCurrentPosition(pos => {
        document.getElementById('f_lat').value = pos.coords.latitude.toFixed(8);
        document.getElementById('f_lng').value = pos.coords.longitude.toFixed(8);
        alert('✅ ใช้ตำแหน่งปัจจุบันแล้ว');
        btns.forEach(b=> b.disabled=false);
      }, err => {
        alert('ไม่สามารถรับตำแหน่งได้: ' + (err.message||err.code));
        btns.forEach(b=> b.disabled=false);
      }, { enableHighAccuracy:true, timeout:8000 });
    },

    async create(){
      const payload = readForm();
      const res = await fetchJSON('/api/bookstores', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(payload)});
      if(res.ok){
        alert('เพิ่มร้านสำเร็จ');
        try{ localStorage.setItem('new_store_added', Date.now().toString()); }catch(e){}
        try{ window.location.href = 'home.html#added'; }catch(e){ loadStores(); }
      } else {
        if(res.status===0){
          // Offline fallback: save to localStorage
          const arr = getOfflineStores();
          const offlineId = -Date.now();
          arr.push({ id: offlineId, ...payload });
          setOfflineStores(arr);
          alert('✅ บันทึกสำเร็จ (ออฟไลน์): ร้านถูกเพิ่มในเครื่อง และจะแสดงในหน้า Home');
          try{ localStorage.setItem('new_store_added', Date.now().toString()); }catch(e){}
          try{ window.location.href = 'home.html#added'; }catch(e){ loadStores(); }
        } else {
          const msg = (res.data && (res.data.message||res.data.error)) || 'ตรวจสอบข้อมูลที่จำเป็น';
          alert('เพิ่มร้านไม่สำเร็จ: ' + msg);
        }
      }
    }
  };

  function insertFileModeBanner(){
    const banner = document.createElement('div');
    banner.style.cssText = 'background:#fff3cd;color:#664d03;border:1px solid #ffecb5;padding:8px 12px;border-radius:8px;margin:10px 0;';
    banner.innerHTML = 'คุณกำลังเปิดไฟล์แบบโดยตรง (file://) ทำให้เรียก API ไม่ได้ — โปรดรันเซิร์ฟเวอร์แล้วเปิดผ่าน <code>http://127.0.0.1:5000/admin.html</code>';
    const header = document.querySelector('header');
    (header?.parentNode||document.body).insertBefore(banner, header?.nextSibling||document.body.firstChild);
  }

  document.addEventListener('DOMContentLoaded', ()=>{
    if(location.protocol === 'file:') insertFileModeBanner();
    loadStores();
    loadInputs();
    window.Admin = Admin;
  });
})();
