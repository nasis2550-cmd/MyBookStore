(function(){
  const form = document.getElementById('bookstoreForm');
  if(!form) return;
  const API_BASE = (()=>{
    const attr = document.documentElement?.getAttribute('data-api-base');
    if(attr) return attr.replace(/\/$/, '');
    const stored = localStorage.getItem('bookstore_api_base');
    if(stored) return stored.replace(/\/$/, '');
    if(location.protocol === 'file:' || location.origin === 'null'){
      return 'http://localhost:8080';
    }
    const host = (location.hostname || '').toLowerCase();
    const port = location.port || '';
    if((host === 'localhost' || host === '127.0.0.1') && (port === '3000' || port === '3001')){
      return 'http://127.0.0.1:3001';
    }
    return '';
  })();
  window.BookstoreAPI = {
    get base(){ return API_BASE; },
    setBase(newBase=''){
      const clean = newBase.trim().replace(/\/$/, '');
      if(clean){ localStorage.setItem('bookstore_api_base', clean); }
      else { localStorage.removeItem('bookstore_api_base'); }
      location.reload();
    }
  };
  function apiUrl(path){
    if(!path.startsWith('/')) path = '/' + path;
    return API_BASE ? `${API_BASE}${path}` : path;
  }
  function resolveMediaUrl(url){
    if(!url) return '';
    if(/^data:/i.test(url) || /^https?:\/\//i.test(url)) return url;
    if(url.startsWith('//')){
      return (window.location.protocol || 'http:') + url;
    }
    const base = API_BASE || (location.origin && location.origin !== 'null' ? location.origin : 'http://localhost:8080');
    if(url.startsWith('/')){
      return `${base}${url}`;
    }
    return `${base}/${url}`;
  }
  function explainNetworkError(err){
    const msg = err?.message || '';
    if(/Failed to fetch/i.test(msg)) return 'เชื่อมต่อ API ไม่ได้ (ตรวจสอบว่าเซิร์ฟเวอร์รันอยู่หรือไม่)';
    if(/NetworkError/i.test(msg)) return 'เชื่อมต่อเครือข่ายไม่ได้หรือถูกบล็อก';
    return msg || 'เกิดข้อผิดพลาดขณะเชื่อมต่อเซิร์ฟเวอร์';
  }
  const mode = form.dataset.mode || 'create';
  const statusBox = document.getElementById('formStatus');
  const previewImg = document.getElementById('imagePreview');
  const locationPreview = document.getElementById('locationPreview');
  const uploadInput = document.getElementById('imageInput');
  const autoLocationBtn = document.getElementById('autoLocation');
  const storePicker = document.getElementById('storePicker');
  const managerKeyField = document.getElementById('editManagerKey');
  const deleteBtn = document.getElementById('deleteStoreBtn');
  const DEFAULT_MANAGER_KEY = 'dev-manager';
  let managerKey = sessionStorage.getItem('manager_key') || '';
  if(mode === 'edit' && !managerKey){
    managerKey = DEFAULT_MANAGER_KEY;
    sessionStorage.setItem('manager_key', managerKey);
  }
  if(managerKeyField){
    managerKeyField.value = managerKey;
    managerKeyField.addEventListener('input', e => {
      managerKey = e.target.value.trim();
      sessionStorage.setItem('manager_key', managerKey);
    });
  }
  let currentStoreId = null;
  let uploadMeta = null;
  let localPreviewUrl = null;

  function setStatus(message, kind='ok', persistMs=5500){
    if(!statusBox) return;
    const cls = kind === 'err' ? 'msg err' : (kind === 'info' ? 'msg info' : 'msg ok');
    statusBox.innerHTML = `<div class="${cls}">${message}</div>`;
    if(persistMs){
      clearTimeout(setStatus.timer);
      setStatus.timer = setTimeout(()=>{ statusBox.innerHTML=''; }, persistMs);
    }
  }

  function toNumber(value){
    if(value === undefined || value === null || value === '') return undefined;
    const num = Number(value);
    return Number.isNaN(num) ? undefined : num;
  }

  function collectPayload(){
    const data = new FormData(form);
    const payload = {};
    data.forEach((v,k)=>{ payload[k] = typeof v === 'string' ? v.trim() : v; });
    if(uploadMeta){
      payload.image_url = uploadMeta.variants?.medium || uploadMeta.variants?.large || uploadMeta.original;
      payload.image_thumb_url = uploadMeta.variants?.thumb || uploadMeta.variants?.medium;
    }
    if(payload.rating !== undefined && payload.rating !== ''){
      const ratingNum = toNumber(payload.rating);
      payload.rating = ratingNum !== undefined ? Number(ratingNum.toFixed(1)) : undefined;
    } else {
      delete payload.rating;
    }
    const lat = toNumber(payload.latitude ?? payload.lat);
    const lng = toNumber(payload.longitude ?? payload.lng);
    if(lat !== undefined) payload.latitude = lat;
    if(lng !== undefined) payload.longitude = lng;
    if(!payload.tags && payload.category) payload.tags = payload.category;
    ['description','address','phone','hours','tags','image_url','image_thumb_url'].forEach(key=>{
      if(payload[key] === '') payload[key] = null;
    });
    return payload;
  }

  function updatePreview(url){
    if(!previewImg) return;
    const resolved = resolveMediaUrl(url);
    if(resolved){
      previewImg.src = resolved;
      previewImg.style.display = 'block';
    } else {
      previewImg.removeAttribute('src');
      previewImg.style.display = 'none';
    }
  }

  function updateLocationPreview(lat, lng){
    if(!locationPreview) return;
    if(lat && lng){
      locationPreview.textContent = `📍 ${Number(lat).toFixed(6)}, ${Number(lng).toFixed(6)}`;
    } else {
      locationPreview.textContent = '📍 ยังไม่กำหนดพิกัด';
    }
  }

  function updateDeleteButtonState(){
    if(!deleteBtn) return;
    const enabled = Boolean(currentStoreId);
    deleteBtn.disabled = !enabled;
    deleteBtn.style.opacity = enabled ? '1' : '0.5';
  }

  function showLocalPreview(file){
    if(!previewImg || !file) return;
    if(localPreviewUrl){ URL.revokeObjectURL(localPreviewUrl); }
    localPreviewUrl = URL.createObjectURL(file);
    updatePreview(localPreviewUrl);
  }

  async function uploadImage(file){
    const data = new FormData();
    data.append('image', file);
    setStatus('กำลังอัปโหลดรูป...', 'info');
    const res = await fetch(apiUrl('/api/bookstores/upload'), { method:'POST', body: data });
  const json = await res.json().catch(()=>({}));
  if(!res.ok) throw new Error(json.message || json.error || json.status || 'อัปโหลดรูปไม่สำเร็จ');
    uploadMeta = json;
  const chosen = json.variants?.large || json.variants?.medium || json.original;
  updatePreview(chosen);
    setStatus('อัปโหลดรูปสำเร็จ', 'ok');
  }

  uploadInput?.addEventListener('change', e => {
    const file = e.target.files?.[0];
    if(!file) return;
    showLocalPreview(file);
    uploadImage(file).catch(err => setStatus(explainNetworkError(err), 'err'));
  });

  autoLocationBtn?.addEventListener('click', ()=>{
    if(!navigator.geolocation) return setStatus('อุปกรณ์ไม่รองรับการระบุตำแหน่ง', 'err');
    setStatus('กำลังขอตำแหน่ง...', 'info');
    navigator.geolocation.getCurrentPosition(pos => {
      const lat = pos.coords.latitude.toFixed(6);
      const lng = pos.coords.longitude.toFixed(6);
      form.latitude.value = lat;
      form.longitude.value = lng;
      updateLocationPreview(lat, lng);
      setStatus('ดึงตำแหน่งสำเร็จ', 'ok');
    }, err => {
      setStatus('ใช้ตำแหน่งไม่ได้: ' + (err.message || err.code), 'err');
    }, { enableHighAccuracy:true, timeout:15000 });
  });

  function fillForm(shop){
    if(!shop) return;
    form.name.value = shop.name || '';
    form.description.value = shop.description || '';
    form.address.value = shop.address || '';
    form.phone.value = shop.phone || '';
    form.hours.value = shop.hours || '';
    form.tags.value = shop.tags || '';
    form.rating.value = shop.rating ?? '';
    form.latitude.value = shop.latitude ?? '';
    form.longitude.value = shop.longitude ?? '';
  if(form.image_url) form.image_url.value = shop.image_url || '';
  if(form.image_thumb_url) form.image_thumb_url.value = shop.image_thumb_url || '';
    updateLocationPreview(form.latitude.value, form.longitude.value);
  const variantUrl = shop.image_variants?.find?.(v => v.type === 'main')?.url;
  updatePreview(variantUrl || shop.image_url || shop.image_thumb_url || '');
    uploadMeta = null;
  }

  async function submitForm(e){
    e.preventDefault();
    try{
      if(mode === 'edit' && !currentStoreId){
        setStatus('กรุณาเลือกร้านที่ต้องการแก้ไข', 'err');
        return;
      }
      if(mode === 'edit' && !managerKey){
        setStatus('ต้องใส่ Manager Key เพื่อบันทึก', 'err');
        return;
      }
      const payload = collectPayload();
      if(!payload.name){
        setStatus('กรุณากรอกชื่อร้าน', 'err');
        return;
      }
      if(mode === 'create' && (payload.latitude === undefined || payload.longitude === undefined)){
        setStatus('เพิ่มร้านใหม่ต้องระบุพิกัด (Lat/Lng)', 'err');
        return;
      }
      if(payload.rating !== undefined && (payload.rating < 0 || payload.rating > 5)){
        setStatus('คะแนนต้องอยู่ระหว่าง 0-5', 'err');
        return;
      }
    const endpointPath = mode === 'edit' ? `/api/bookstores/${currentStoreId}` : '/api/bookstores';
      const endpoint = apiUrl(endpointPath);
      const method = mode === 'edit' ? 'PUT' : 'POST';
      const headers = { 'Content-Type': 'application/json' };
      if(mode === 'edit' && managerKey) headers['x-manager-key'] = managerKey;
      setStatus('กำลังบันทึก...', 'info');
      const bodyPayload = { ...payload };
      if(mode === 'edit' && managerKey){
        bodyPayload.manager_key = managerKey;
      }
      const res = await fetch(endpoint, { method, headers, body: JSON.stringify(bodyPayload) });
      const json = await res.json().catch(()=>({}));
      if(!res.ok){
        // support both { error:.. } and { message:.. } shaped responses from different backends
        setStatus(json.message || json.error || json.status || 'บันทึกไม่สำเร็จ', 'err');
        return;
      }
      if(mode === 'edit'){
        setStatus('อัปเดตร้านเรียบร้อย', 'ok');
      }
      if(mode === 'create'){
        form.reset();
        uploadMeta = null;
        updatePreview('');
        updateLocationPreview();
        localStorage.setItem('new_store_added', Date.now().toString());
        setStatus('ส่งคำขอเพิ่มร้านแล้ว ระบบจะรอผู้ดูแลอนุมัติ', 'info');
        updateDeleteButtonState();
      } else {
        const shop = json.shop || json;
        if(shop && typeof shop === 'object'){
          fillForm(shop);
        }
      }
    }catch(err){
      setStatus(explainNetworkError(err), 'err');
    }
  }

  async function loadStorePicker(){
    if(!storePicker) return;
    try{
      storePicker.innerHTML = '<option value="">เลือกชื่อร้านเพื่อแก้ไข</option>';
      const res = await fetch(apiUrl('/api/bookstores?sort=latest&status=approved,pending,rejected'));
      const json = await res.json().catch(()=>[]);
      const list = Array.isArray(json) ? json : (json.data || []);
      const optionsHtml = list.map(s => {
        const statusLabel = (s.status && s.status !== 'approved') ? `[${s.status}] ` : '';
        return `<option value="${s.id}">${statusLabel}${s.name}</option>`;
      }).join('');
      storePicker.innerHTML = '<option value="">เลือกชื่อร้านเพื่อแก้ไข</option>' + optionsHtml;
    }catch(e){
      setStatus(explainNetworkError(e) || 'โหลดรายการร้านไม่สำเร็จ', 'err');
    }
  }

  storePicker?.addEventListener('change', async e => {
    const id = e.target.value;
    if(!id){
      currentStoreId = null;
      form.reset();
      uploadMeta = null;
      updatePreview('');
      updateLocationPreview();
      updateDeleteButtonState();
      return;
    }
    try{
  const res = await fetch(apiUrl(`/api/bookstores/${id}`));
  const json = await res.json();
  if(!res.ok) throw new Error(json.message || json.error || json.status || 'โหลดข้อมูลร้านไม่สำเร็จ');
      currentStoreId = json.shop?.id || Number(id);
      fillForm(json.shop);
  const variant = json.shop?.image_variants?.find(v=>v.type==='main')?.url;
  updatePreview(variant || json.shop?.image_url || json.shop?.image_thumb_url || '');
      setStatus(`กำลังแก้ไข: ${json.shop?.name || ''}`, 'info', 3200);
      updateDeleteButtonState();
    }catch(err){
      setStatus(explainNetworkError(err), 'err');
    }
  });

  deleteBtn?.addEventListener('click', async ()=>{
    if(!currentStoreId){
      setStatus('โปรดเลือกร้านก่อนลบ', 'err');
      return;
    }
    if(!managerKey){
      setStatus('ต้องใส่ Manager Key เพื่อยืนยันการลบ', 'err');
      return;
    }
    const storeName = (form.name.value || storePicker?.selectedOptions?.[0]?.textContent || '').trim();
    if(!storeName){
      setStatus('ไม่พบชื่อร้านที่จะลบ', 'err');
      return;
    }
    const typed = prompt(`เพื่อยืนยันการลบ โปรดพิมพ์ชื่อร้านให้ตรงกับข้อมูล:\n${storeName}`);
    if(typed === null) return; // user cancelled
    if(storeName.trim() !== typed.trim()){
      setStatus('ชื่อร้านไม่ตรง ไม่สามารถลบได้', 'err');
      return;
    }
    try{
      setStatus('กำลังลบร้าน...', 'info');
  const res = await fetch(apiUrl(`/api/bookstores/${currentStoreId}`), {
        method: 'DELETE',
        headers: {
          'Content-Type': 'application/json',
          'x-manager-key': managerKey
        },
        body: JSON.stringify({ manager_key: managerKey, confirm_name: typed })
      });
      const json = await res.json().catch(()=>({}));
      if(!res.ok){
        setStatus(json.message || json.error || json.status || 'ลบร้านไม่สำเร็จ', 'err');
        return;
      }
      setStatus('ลบร้านเรียบร้อย (มีเก็บประวัติ)', 'ok');
      // remove option from picker and reset form
      const option = storePicker?.querySelector(`option[value="${currentStoreId}"]`);
      option?.remove();
      currentStoreId = null;
      form.reset();
      uploadMeta = null;
      updatePreview('');
      updateLocationPreview();
      updateDeleteButtonState();
    }catch(err){
      setStatus(explainNetworkError(err), 'err');
    }
  });

  form.addEventListener('submit', submitForm);

  if(storePicker){
    loadStorePicker();
  }
  updateDeleteButtonState();
})();
