(function(){
  const form = document.getElementById('chat-form');
  const input = document.getElementById('chat-input');
  const output = document.getElementById('chat-output');

  function renderSuggestions(list){
    if (!Array.isArray(list) || list.length === 0){
      output.innerHTML = '<div class="text-muted">No suggestions found. Try a different query like "high protein vegetarian".</div>';
      return;
    }
    const items = list.map(s => `
      <div class="list-group-item">
        <div class="d-flex w-100 justify-content-between">
          <h5 class="mb-1">${escapeHtml(s.name)}</h5>
          <small class="text-muted">~ ${s.kg_co2_per_kg} kg CO₂/kg</small>
        </div>
        <p class="mb-1">${escapeHtml(s.reason || '')}</p>
      </div>
    `).join('');
    output.innerHTML = `<div class="list-group">${items}</div>`;
  }

  function escapeHtml(str){
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  if(form){
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const query = input.value.trim();
      if(!query) return;
      output.innerHTML = '<div class="text-muted">Thinking…</div>';
      try{
        const res = await fetch('/api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ query })
        });
        if(!res.ok){
          throw new Error('Request failed');
        }
        const data = await res.json();
        renderSuggestions(data);
      }catch(err){
        output.innerHTML = '<div class="text-danger">Something went wrong. Please try again.</div>';
      }
    });
  }
})();
