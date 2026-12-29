
      let supabase = null;
      const connect = async () => { const {createClient} = await import('https://esm.sh/@supabase/supabase-js@2'); supabase=createClient('https://nldekfmoswqecdvydoee.supabase.co', 'sb_publishable_daAJCobNvEO5i8QPfhFA1A_V0YP0yCY', {auth:{persistSession:false,autoRefreshToken:false,detectSessionInUrl:false}}); };
      const $ = id => document.getElementById(id);
      const t=(hi,en)=>document.documentElement.lang==='en'?en:hi;

      window.allJobSources = [];
      window.allGovtServices = [];
      window.govtStudyPortals = [];
      window.adminStudyItems = [];
      window.publishedUpdates = [];

      const clean = v => String(v || "").trim();
      window.escapeHtml = v => String(v ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
      window.httpsUrl = v => { try { const u = new URL(v); return u.protocol === "https:" ? u.href : ""; } catch { return ""; } };
      const escape = window.escapeHtml, httpsUrl = window.httpsUrl;

      window.officialUrl = function(value) {
        try {
          if (/[\\\x00-\x20\x7f]/.test(String(value||'').trim())) return '';
          const u = new URL(value), h = u.hostname.toLowerCase();
          const exact = ['ibps.in','www.ibps.in','ibpsreg.ibps.in','sbi.co.in','www.sbi.co.in','sbi.bank.in','www.sbi.bank.in','rbi.org.in','www.rbi.org.in','nta.ac.in','www.nta.ac.in','rrcnr.org','www.rrcnr.org','app.rrcnr.org','ndl.iitkgp.ac.in'];
          return u.protocol === 'https:' && !u.port && !u.username && !u.password && (h.endsWith('.gov.in') || h.endsWith('.nic.in') || exact.includes(h)) ? u.href : '';
        } catch { return ''; }
      };
      window.publicPdf = function(value) {
        try {
          if (/[\\\x00-\x20\x7f]/.test(String(value||'').trim())) return '';
          const u = new URL(value);
          if (u.hostname === 'nldekfmoswqecdvydoee.supabase.co') return u.protocol === 'https:' && !u.username && !u.password && !u.port && !u.search && u.pathname.startsWith('/storage/v1/object/public/portal-pdfs/') ? u.href : '';
          return window.officialUrl(value);
        } catch { return ''; }
      };
      let detailRoutes = new Map();
      const categoryPaths={jobs:'/latest-jobs/',admitCards:'/admit-card/',results:'/results/',currentAffairs:'/current-affairs/',books:'/study-material/',emitraForms:'/services/'};
      window.detailSlug = item => {
        const id=String(item.id||'').replace(/[^a-zA-Z0-9]/g,'').slice(0,8).toLowerCase();
        return id && detailRoutes.get(id) || '';
      };
      async function loadRoutes(){
        if(window.AEM_DEMO) return;
        try {
          const r=await fetch('/sitemap.xml',{signal:AbortSignal.timeout(8000)});if(!r.ok)return;
          const doc=new DOMParser().parseFromString(await r.text(),'application/xml');
          for(const loc of doc.getElementsByTagName('loc')){
            const u=new URL(loc.textContent);const m=u.pathname.match(/^\/updates\/[a-zA-Z0-9-]+-([a-zA-Z0-9]{8})\.html$/);
            if(u.origin==='https://apnaemitra.in' && m) detailRoutes.set(m[1].toLowerCase(),u.pathname);
          }
        }catch{}
      }
      // 1. Status Tracker
      $("track-status-btn").addEventListener("click", async () => {
        const phone = clean($("track-phone-input").value), token = clean($("track-token-input").value), box = $("track-status-result");
        if (!/^[0-9]{10}$/.test(phone) || !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(token)) {
          box.classList.remove("hidden");
          box.innerHTML = `<p class="text-xs text-red-600 font-semibold">${t('कृपया 10 अंकों का मोबाइल नंबर और सही Tracking Token दर्ज करें।','Please enter a 10-digit mobile number and a valid tracking token.')}</p>`;
          return;
        }
        box.classList.remove("hidden");
        box.innerHTML = `<p class="text-xs text-slate-500">${t('सत्यापित किया जा रहा है...','Verifying…')}</p>`;
        if (window.AEM_DEMO || !supabase) { box.textContent = window.AEM_DEMO ? 'DEMO: वास्तविक आवेदन की जांच नहीं की जाती।' : 'कनेक्शन उपलब्ध नहीं है। बाद में पुनः प्रयास करें।'; return; }
        const btn=$('track-status-btn'); btn.disabled=true;
        let data,error;
        try { ({data,error}=await supabase.rpc('track_application_secure', {p_token:token,p_mobile:phone})); }
        catch(e){error=e;} finally {btn.disabled=false;}
        if(error){box.textContent=t('स्थिति जांच नहीं सकी। बाद में पुनः प्रयास करें।','Unable to check status. Please try again later.');return;}
        if (!Array.isArray(data) || !data.length) {
          box.innerHTML = `<p class="text-xs text-amber-800 bg-amber-50 p-2 rounded-lg">${t('कोई आवेदन नहीं मिला। कृपया विवरण पुनः जांचें।','No application found. Please check the details.')}</p>`;
          return;
        }
        box.innerHTML = data.map(i => `<div class="bg-slate-50 border rounded-lg p-2.5 text-xs"><div class="flex justify-between"><strong>${t('स्टेटस','Status')}</strong><span class="px-2 py-0.5 rounded-full font-bold bg-emerald-100 text-emerald-800">${escape(i.status || 'Pending')}</span></div><p class="text-[11px] text-slate-500 mt-1">तिथि: ${new Date(i.created_at).toLocaleDateString('hi-IN')}</p></div>`).join("");
      });

      // 2. Job Sources
      window.shortPortalName = name => {
        const f = String(name || '').trim();
        const map = [[/sbi/i,'SBI Careers'],[/\bibps\b/i,'IBPS'],[/railway recruitment board/i,'RRB'],[/rajasthan staff selection/i,'RSSB'],[/rajasthan public service/i,'RPSC'],[/staff selection commission/i,'SSC'],[/union public service/i,'UPSC'],[/reserve bank/i,'RBI'],[/national testing/i,'NTA'],[/dsssb/i,'DSSSB'],[/india post/i,'India Post']];
        for (const [rx, lbl] of map) if (rx.test(f)) return lbl;
        return f;
      };
      window.renderJobSourcesGrid = list => {
        if(window.dataErrors?.sources){$('public-job-sources-grid').textContent=t('भर्ती स्रोत लोड नहीं हुए।','Recruitment sources could not load.');return;}
        const items = (list || window.allJobSources).filter(s => !!window.officialUrl(s.official_url));
        $("public-job-sources-grid").innerHTML = items.map(s => {
          const boards = (Array.isArray(s.notice_board_urls) ? s.notice_board_urls : []).map((u, i) => window.officialUrl(u) ? `<a href="${escape(window.officialUrl(u))}" target="_blank" rel="noopener noreferrer" class="bg-emerald-50 text-emerald-800 border border-emerald-200 font-bold rounded-lg inline-flex items-center">Notice ${i+1}</a>` : '').join('');
          return `<div class="bg-slate-50 border border-slate-200 rounded-xl p-3 flex flex-col justify-between"><h3 class="font-bold text-slate-900 text-sm">${escape(window.shortPortalName(s.organization))}</h3><div class="portal-actions"><a href="${escape(window.officialUrl(s.official_url))}" target="_blank" rel="noopener noreferrer" class="bg-primary-900 text-white font-bold rounded-lg inline-flex items-center">Official</a>${boards}</div></div>`;
        }).join("") || `<p class="text-xs text-slate-500 col-span-full text-center py-4">${t('कोई पोर्टल नहीं मिला।','No portal found.')}</p>`;
      };

      // 3. Books & Study
      window.renderCombinedStudyGrid = (filterType = 'all', q = '') => {
        const ql = q.trim().toLowerCase(), combined = [];
        window.adminStudyItems.forEach(x => {
          if ((filterType === 'all' || filterType === x.category) && (!ql || ([x.title,x.organization,x.description,x.category].join(' ')).toLowerCase().includes(ql))) {
            const isCA = x.category === 'currentAffairs', pdf = window.publicPdf(x.file_url), link = pdf || window.officialUrl(x.official_url);
            combined.push(`<article class="bg-white border ${isCA ? 'border-amber-300' : 'border-slate-200'} rounded-xl p-3 flex flex-col justify-between"><div><span class="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full ${isCA ? 'bg-amber-500 text-white' : 'bg-blue-100 text-primary-900'}">${isCA ? 'Current Affairs' : 'Books / PDF'}</span><h3 class="font-bold text-slate-900 text-sm mt-2">${escape(x.title)}</h3>${x.description ? `<details class="resource-description"><summary>${t('विवरण +','Details +')}</summary><p class="text-xs text-slate-600 whitespace-pre-line">${escape(x.description)}</p></details>` : ''}</div><div class="mt-3 pt-2 border-t">${link ? `<a href="${escape(link)}" target="_blank" rel="noopener noreferrer" class="w-full block text-center bg-emerald-600 text-white text-xs font-bold py-2 rounded-lg">${pdf ? t('PDF देखें','View PDF') : t('स्रोत देखें','View source')}</a>` : `<span class="text-xs text-amber-700 block text-center">${t('जल्द उपलब्ध','Coming soon')}</span>`}</div></article>`);
          }
        });
        window.govtStudyPortals.filter(p => window.officialUrl(p.official_url)).forEach(p => {
          if ((filterType === 'all' || filterType === 'study_portal') && (!ql || ([p.title,p.description,p.category].join(' ')).toLowerCase().includes(ql))) {
            combined.push(`<article class="bg-white border border-blue-200 rounded-xl p-3 flex flex-col justify-between"><div><span class="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-blue-50 text-primary-900">${escape(p.category)}</span><h3 class="font-bold text-slate-900 text-sm mt-2">${escape(p.title)}</h3></div><div class="mt-3 pt-2 border-t"><a href="${escape(window.officialUrl(p.official_url) || '#books-section')}" target="_blank" rel="noopener noreferrer" class="w-full block text-center bg-primary-900 text-white text-xs font-bold py-2 rounded-lg">${t('पोर्टल खोलें →','Open portal →')}</a></div></article>`);
          }
        });
        $("books-public-grid").innerHTML = combined.join("") || `<p class="text-xs text-slate-500 col-span-full text-center py-4">${t('कोई सामग्री उपलब्ध नहीं है।','No material available.')}</p>`;
      };
      window.filterStudyMaterials = (type, btn) => {
        document.querySelectorAll('.study-tab-btn').forEach(b => b.className = "study-tab-btn bg-slate-100 text-slate-800 text-xs font-bold px-3 py-1.5 rounded-lg");
        if (btn) btn.className = "study-tab-btn bg-primary-900 text-white text-xs font-bold px-3 py-1.5 rounded-lg";
        window.studyType=type; window.renderCombinedStudyGrid(type, $('global-search-input').value);
      };

      // 4. Govt Services
      window.renderGovtServicesPortals = list => {
        if(window.dataErrors?.resources){$('govt-services-portals-grid').textContent=t('सेवाएँ लोड नहीं हुईं।','Services could not load.');return;}
        $("govt-services-portals-grid").innerHTML = (list || window.allGovtServices).filter(s => window.officialUrl(s.official_url)).map(s => `<div class="bg-white border border-slate-200 rounded-xl p-3 flex flex-col justify-between"><div><span class="text-[10px] font-bold bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded-full">${escape(s.category)}</span><h3 class="font-bold text-slate-900 text-sm mt-1.5">${escape(s.title)}</h3></div><a href="${escape(window.officialUrl(s.official_url) || '#govt-services-section')}" target="_blank" rel="noopener noreferrer" class="mt-2 pt-2 border-t text-xs font-bold text-primary-900">${t('पोर्टल खोलें →','Open portal →')}</a></div>`).join("") || `<p class="text-xs text-slate-500 col-span-full text-center py-4">${t('कोई सेवा नहीं मिली।','No service found.')}</p>`;
      };

      // 5. Live Updates
      const updateDetails = new Map();
      let activeDetail = null;
      function refreshOpenDetailRoute() {
        if (!activeDetail) return;
        const entry=updateDetails.get(activeDetail.dataset.updateKey);
        const link=$('update-expanded').querySelector('[data-detail-route]');
        const route=entry && window.detailSlug(entry.item);
        if (link && route) {
          link.href=route;
          link.textContent=t('पूरा विवरण पेज →','Full details →');
        }
      }
      function closeUpdateDetail(restore = false) {
        const panel = $('update-expanded'), prev = activeDetail;
        activeDetail = null;
        document.querySelectorAll('[data-update-key]').forEach(b => { b.setAttribute('aria-expanded', 'false'); b.querySelector('.update-toggle').textContent = '+'; });
        panel.hidden = true; panel.innerHTML = '';
        if (restore && prev) prev.focus();
      }
      window.closeUpdateDetail=closeUpdateDetail;
      function openUpdateDetail(btn) {
        const entry = updateDetails.get(btn.dataset.updateKey);
        if (!entry) return;
        if (activeDetail === btn) { closeUpdateDetail(); return; }
        closeUpdateDetail();
        activeDetail = btn;
        btn.setAttribute('aria-expanded', 'true'); btn.querySelector('.update-toggle').textContent = '−';
        const { item, label } = entry;
        const official = window.officialUrl(item.official_url), file = window.publicPdf(item.file_url), seoUrl = window.detailSlug(item);
        const categoryRoute = !window.AEM_DEMO && categoryPaths[item.category];
        const detailsRoute = seoUrl || categoryRoute;
        const fields = [[t('विभाग','Department'),item.organization],[t('अंतिम तिथि','Last date'),item.last_date],[t('योग्यता','Eligibility'),item.qualification],[t('शुल्क','Fee'),item.fee],[t('विवरण','Description'),item.description]].filter(([, v]) => v && String(v).trim());
        const panel = $('update-expanded');
        panel.innerHTML = `<div class="detail-heading"><h3>${escape(item.title)}</h3><button type="button" data-close-update aria-label="${t('बंद करें','Close details')}">×</button></div><div class="update-detail">${jobBadge(item)}${fields.map(([k, v]) => `<p><strong>${k}:</strong> ${escape(v)}</p>`).join('')}<div class="update-actions">${file ? `<a class="btn-pdf" href="${escape(file)}" target="_blank" rel="noopener noreferrer">${t('PDF देखें','View PDF')}</a>` : ''}${official ? `<a href="${escape(official)}" target="_blank" rel="noopener noreferrer">${escape(label)}</a>` : ''}${detailsRoute ? `<a class="btn-seo" data-detail-route href="${escape(detailsRoute)}">${seoUrl?t('पूरा विवरण पेज →','Full details →'):t('श्रेणी की सूचनाएं →','Category updates →')}</a>` : ''}</div></div>`;
        panel.hidden = false; panel.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
      }
      $('live-updates-wrapper').addEventListener('click', e => { const b = e.target.closest('[data-update-key]'); if (b) openUpdateDetail(b); });
      $('update-expanded').addEventListener('click', e => { if (e.target.closest('[data-close-update]')) closeUpdateDetail(true); });

      // Job deadline is based on the Indian calendar day, not UTC or device timezone.
      function jobDateState(row, now = new Date()) {
        if(row.category !== 'jobs') return '';
        const raw = row.last_date;
        if(typeof raw !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(raw) || raw.startsWith('0000-')) return 'unknown';
        const date = new Date(raw+'T00:00:00Z');
        if(!Number.isFinite(date.getTime()) || date.toISOString().slice(0,10)!==raw) return 'unknown';
        const parts=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Kolkata',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(now);
        const v=k=>parts.find(p=>p.type===k).value;
        const today=v('year').padStart(4,'0')+'-'+v('month')+'-'+v('day');
        return raw < today ? 'expired' : 'dated';
      }
      function orderJobRows(rows) {
        const rank={dated:0,unknown:1,expired:2};
        const now=new Date();
        return [...rows].sort((a,b)=>rank[jobDateState(a,now)]-rank[jobDateState(b,now)]);
      }
      function jobBadge(item) {
        const state=jobDateState(item);
        if(!state)return '';
        const label=state==='expired'?t('अंतिम तिथि बीत चुकी','Deadline passed'):state==='unknown'?t('तिथि सत्यापित करें','Verify deadline'):t('अंतिम तिथि','Deadline')+': '+item.last_date;
        return `<span class="aem-job-badge aem-job-${state}" data-job-state="${state}">${escape(label)}</span>`;
      }
      const groups = () => [
        ['jobs', 'jobs-container', ['jobs'], t('नई भर्तियां जल्द अपडेट होंगी।','No current job updates.'), t('आधिकारिक लिंक','Official link')],
        ['admitCards', 'admit-container', ['admitCards'], t('एडमिट कार्ड जल्द अपडेट होंगे।','No current admit cards.'), t('एडमिट कार्ड देखें','View admit card')],
        ['results', 'results-container', ['results'], t('परिणाम जल्द अपडेट होंगे।','No current results.'), t('रिजल्ट देखें','View result')],
        ['study', 'study-updates-container', ['currentAffairs'], t('करेंट अफेयर्स जल्द अपडेट होंगे।','No current affairs updates.'), t('संसाधन देखें','View resource')]
      ];
      window.renderLiveUpdates = (q = '') => {
        const ql = q.trim().toLowerCase();
        closeUpdateDetail(); updateDetails.clear();
        for (const [key, host, cats, empty, label] of groups()) {
          const matched = (window.publishedUpdates || []).filter(i => cats.includes(i.category) && (!ql || [i.title,i.organization,i.description,i.category].join(' ').toLowerCase().includes(ql)));
          const rows = key==='jobs' ? orderJobRows(matched) : matched;
          $(host).innerHTML = rows.length ? rows.map((item, idx) => { const k = `${key}-${idx}`; updateDetails.set(k, { item, label }); return `<button type="button" class="update-item" data-update-key="${k}" aria-expanded="false"><span class="aem-update-label"><span class="update-title">${escape(item.title)}</span>${jobBadge(item)}</span><span class="update-toggle">+</span></button>`; }).join('') : `<p class="update-empty">${window.dataErrors?.content ? t('डेटा लोड नहीं हो सका।','Data could not load.') : ql ? t('खोज में कोई परिणाम नहीं मिला।','No search results.') : empty}</p>`;
          $('count-' + key).textContent = rows.length;
        }
      };

      // Quick Panel
      $('quick-services').addEventListener('click', e => {
        const b = e.target.closest('[data-quick]'), close = e.target.closest('[data-close-quick]');
        if (!b && !close) return;
        const was = b?.getAttribute('aria-expanded') === 'true', panel = $('quick-panel');
        document.querySelectorAll('[data-quick]').forEach(x => { x.setAttribute('aria-expanded', 'false'); x.querySelector('.quick-indicator').textContent = '+'; });
        if (!b || was) { panel.hidden = true; return; }
        b.setAttribute('aria-expanded', 'true'); b.querySelector('.quick-indicator').textContent = '−';
        const key = b.dataset.quick;
        const cfg = { jobs: ['jobs', '/latest-jobs/'], admitCards: ['admitCards', '/admit-card/'], results: ['results', '/results/'], study: ['currentAffairs', '/current-affairs/'], pdf: ['books', '/study-material/'], services: ['services', '/services/'] };
        const [cat, path] = cfg[key]; const url=window.AEM_DEMO?'https://apnaemitra.in'+path:path;
        const matched = key === 'services' ? window.allGovtServices.filter(i=>window.officialUrl(i.official_url)) : key === 'pdf' ? window.adminStudyItems : (window.publishedUpdates || []).filter(i => i.category === cat);
        const list = key==='jobs' ? orderJobRows(matched) : matched;
        panel.innerHTML = `<div class="detail-heading"><h3>${escape(b.querySelector('.quick-label').textContent)}</h3><button type="button" data-close-quick>×</button></div>${list.length ? `<ul class="quick-list">${list.slice(0, 5).map(i => `<li><a href="${escape(window.publicPdf(i.file_url) || window.officialUrl(i.official_url) || window.detailSlug(i) || url)}" target="_blank" rel="noopener noreferrer" class="text-sky-800 underline"><span>${escape(i.title)}${jobBadge(i)}</span></a></li>`).join('')}</ul>` : `<p class="text-xs text-slate-500">${t('प्रदर्शित करने के लिए सामग्री नहीं है।','No content to display.')}</p>`}<div class="quick-links"><a href="${url}">${t('सभी देखें →','View all →')}</a></div>`;
        panel.hidden = false;
      });

      const publicPdf = window.publicPdf, officialUrl = window.officialUrl;
      // Load Data
      async function init() {
        let srcRes,pubRes,contRes;
        if(window.AEM_DEMO){[srcRes,pubRes,contRes]=window.AEM_DEMO;}
        else {
        // Canonical routes are useful, but published rows can render independently.
        void loadRoutes().then(refreshOpenDetailRoute);
        try { await connect(); } catch { showLoadFailure(); return; }
        const requests = [
          supabase.from('job_sources').select('category,organization,official_url,notice_board_urls').eq('is_active', true).order('category'),
          supabase.from('public_resources').select('resource_type,category,title,description,official_url').eq('is_active', true),
          supabase.from('portal_content').select('id,title,category,organization,qualification,last_date,fee,description,official_url,file_url,created_at').eq('status', 'published').limit(200).order('created_at', { ascending: false })
        ];
        [srcRes,pubRes,contRes] = (await Promise.allSettled(requests)).map(r=>r.status==='fulfilled'?r.value:{error:true});
        }
        window.dataErrors={sources:!!srcRes.error,resources:!!pubRes.error,content:!!contRes.error};
        window.refreshDataStatus=()=>{const status=$('data-status');status.textContent=window.AEM_DEMO?t('DEMO — केवल नमूना सामग्री; वास्तविक भर्ती नहीं।','DEMO — sample content, not real recruitment.'):Object.values(window.dataErrors).some(Boolean)?t('कुछ सूचनाएं लोड नहीं हुईं। कृपया पुनः प्रयास करें।','Some data could not load. Please retry.'):t('प्रकाशित सूचनाएं लोड हो गईं।','Published data loaded.');};window.refreshDataStatus();
        window.allJobSources = srcRes.data || [];
        window.renderJobSourcesGrid(window.allJobSources);

        const pub = pubRes.data || [];
        window.allGovtServices = pub.filter(x => x.resource_type === 'govt_service');
        window.govtStudyPortals = pub.filter(x => x.resource_type === 'study_portal');
        window.renderGovtServicesPortals(window.allGovtServices);

        const data = contRes.data || [];
        window.adminStudyItems = data.filter(x => x.category === 'books' || x.category === 'currentAffairs');
        window.renderCombinedStudyGrid('all');
        window.publishedUpdates = data;
        window.renderLiveUpdates();

        window.renderForms=(q='')=>{
        const forms = data.filter(i => i.category === 'emitraForms' && [i.title,i.organization,i.description,i.category].join(' ').toLowerCase().includes(q));
        $('emitra-forms-section').classList.toggle('hidden',!forms.length);
        if (forms.length) {
          $('emitra-forms-section').classList.remove('hidden');
          $('emitra-forms-container').innerHTML = forms.map(f => `<div class="bg-slate-50 border rounded-xl p-3 flex flex-col justify-between"><h4 class="font-bold text-sm">${escape(f.title)}</h4><p class="text-xs text-slate-600 my-1">${escape(f.description)}</p>${publicPdf(f.file_url) ? `<a href="${escape(publicPdf(f.file_url))}" target="_blank" rel="noopener noreferrer" class="mt-2 block text-center bg-emerald-600 text-white text-xs font-bold py-2 rounded-lg">${t('PDF डाउनलोड करें','Download PDF')}</a>` : ''}</div>`).join('');
        } else $('emitra-forms-container').replaceChildren();
        }; window.renderForms();
      }
      function showLoadFailure(){
        window.dataErrors={sources:true,resources:true,content:true};
        window.refreshDataStatus=()=>{$('data-status').textContent=t('डेटा कनेक्शन उपलब्ध नहीं है। नीचे श्रेणी की सूचनाएं खोलें या पेज रीफ्रेश करें।','Data connection unavailable. Open category updates below or refresh the page.');};
        window.refreshDataStatus();
        for(const id of ['jobs-container','admit-container','results-container','study-updates-container','public-job-sources-grid','books-public-grid','govt-services-portals-grid']) $(id).textContent=t('डेटा लोड नहीं हो सका।','Data could not load.');
      }
      init().then(()=>window.handleGlobalSearch?.(false)).catch(showLoadFailure);

    