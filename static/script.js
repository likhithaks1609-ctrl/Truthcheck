async function verifyNews(){
  const claim=document.getElementById("claim").value.trim();
  const status=document.getElementById("status"), result=document.getElementById("result"), btn=document.getElementById("verifyBtn");
  result.classList.add("hidden"); status.textContent="";
  if(claim.length<12){status.textContent="Please enter a longer news claim.";return;}
  btn.disabled=true;btn.textContent="Searching for evidence...";
  status.textContent="Looking for related coverage. This may take a few seconds.";
  try{
    const response=await fetch("/verify",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({claim})});
    const data=await response.json();
    if(!response.ok) throw new Error(data.error||"Something went wrong.");
    const items=data.articles.length?data.articles.map(a=>`<li><a href="${escapeHtml(a.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(a.title)}</a><div class="meta">${escapeHtml(a.domain||"Source")} · ${escapeHtml(a.date||"Date unavailable")}</div></li>`).join(""):"<li>No related articles were returned.</li>";
    result.innerHTML=`<span class="verdict">${data.verdict}</span><h3>Claim submitted</h3><p>${escapeHtml(data.claim)}</p><h3>Assessment</h3><p>${escapeHtml(data.explanation)}</p><h3>Related sources (${data.articles.length})</h3><ul class="sources">${items}</ul><div class="notice">${escapeHtml(data.notice)}</div>`;
    result.classList.remove("hidden");status.textContent="Search complete.";
  }catch(e){status.textContent=e.message||"Unable to complete the search. Check your internet connection and try again.";}
  finally{btn.disabled=false;btn.innerHTML='Check this news <span>→</span>';}
}
function escapeHtml(value){return String(value).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
