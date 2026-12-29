// Pure content-review helpers; no network, no credentials, no database writes.
const officialHosts = new Set(['ibps.in','www.ibps.in','ibpsreg.ibps.in','sbi.co.in','www.sbi.co.in','sbi.bank.in','www.sbi.bank.in','rbi.org.in','www.rbi.org.in','nta.ac.in','www.nta.ac.in','rrcnr.org','www.rrcnr.org','app.rrcnr.org','ndl.iitkgp.ac.in']);
export const recruitment = new Set(['jobs','admitCards','results','schemes']);
export function safeHttps(value) {
  if (typeof value !== 'string' || /[\\\x00-\x20\x7f]/.test(value)) return '';
  try { const u = new URL(value); return u.protocol === 'https:' && !u.username && !u.password && (!u.port || u.port === '443') ? u.href : ''; } catch { return ''; }
}
export function officialLink(value) {
  const url = safeHttps(value);
  if (!url) return '';
  const host = new URL(url).hostname;
  return host.endsWith('.gov.in') || host.endsWith('.nic.in') || officialHosts.has(host) ? url : '';
}
export function publicFile(value) {
  const url = safeHttps(value);
  if (!url) return '';
  const u = new URL(url);
  if (u.hostname === 'nldekfmoswqecdvydoee.supabase.co') {
    return u.pathname.startsWith('/storage/v1/object/public/portal-pdfs/') && !u.search && !u.hash ? url : '';
  }
  return officialLink(url);
}
// Use the Indian calendar day, not UTC or the operator's local time zone.
export function todayIST(now = new Date()) {
  const parts = new Intl.DateTimeFormat('en-GB', {timeZone:'Asia/Kolkata',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(now);
  const value = k => parts.find(p => p.type === k).value;
  return value('year').padStart(4,'0')+'-'+value('month')+'-'+value('day');
}
export function validISODate(value) {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value) || value.startsWith('0000-')) return false;
  const date = new Date(value+'T00:00:00Z');
  return Number.isFinite(date.getTime()) && date.toISOString().slice(0,10) === value;
}
export function jobDeadlineState(row, today = todayIST()) {
  if (row.category !== 'jobs') return 'not_applicable';
  const date = row.last_date;
  if (date === undefined || date === null || date === '') return 'missing';
  if (!validISODate(date)) return 'invalid';
  return date < today ? 'expired' : 'open';
}
export function reviewIssues(row, upload = false, today = todayIST()) {
  const issues = [];
  if (!String(row.title || '').trim()) issues.push('शीर्षक आवश्यक');
  if (row.official_url && !officialLink(row.official_url)) issues.push('आधिकारिक URL जांचें');
  if (recruitment.has(row.category) && !officialLink(row.official_url)) issues.push('मूल आधिकारिक सूचना जरूरी');
  // Blank deadlines remain allowed (rolling recruitment / not yet announced).
  // An admit-card/result date may be historical, so only jobs use an expiry gate.
  if (['jobs','admitCards','results'].includes(row.category) && row.last_date != null && row.last_date !== '' && !validISODate(row.last_date)) issues.push('अंतिम तिथि का सही दिनांक जांचें');
  if (jobDeadlineState(row, today) === 'expired') issues.push('भर्ती की आवेदन अंतिम तिथि बीत चुकी है; मूल संशोधित सूचना जांचें');
  if (row.category === 'currentAffairs' && !officialLink(row.official_url) && !publicFile(row.file_url) && !upload) issues.push('आधिकारिक स्रोत या सार्वजनिक समीक्षा किया PDF जरूरी');
  if (row.file_url && !publicFile(row.file_url) && !upload) issues.push('पुराना PDF लिंक सुरक्षित नहीं है');
  return [...new Set(issues)];
}
export function reviewRows(rows, category, status, query) {
  const q = String(query || '').trim().toLocaleLowerCase();
  return rows.filter(r => (category === 'all' || r.category === category) &&
    (status === 'all' || (r.status || 'draft') === status) &&
    (!q || [r.title,r.organization,r.description,r.official_url].some(v => String(v || '').toLocaleLowerCase().includes(q))));
}
export function reviewCounts(rows) {
  const out = {draft:0,published:0,archived:0,other:0};
  for (const r of rows) { const k=r.status || 'draft'; out[Object.hasOwn(out,k)?k:'other']++; }
  return out;
}

// The same explicit review gate must apply to the regular save/publish path.
export function publicationIssues(row, upload = false, confirmed = false, today = todayIST()) {
  if (row.status !== 'published') return [];
  return [...reviewIssues(row, upload, today), ...(!confirmed ? ['संपादकीय समीक्षा की पुष्टि आवश्यक'] : [])];
}
export function publicUploadIssues(file) {
  if (!file) return [];
  const types = {'application/pdf': /\.pdf$/i, 'image/jpeg': /\.jpe?g$/i, 'image/png': /\.png$/i, 'image/webp': /\.webp$/i};
  const issues = [];
  if (!Object.hasOwn(types, file.type) || !types[file.type].test(file.name || '')) issues.push('केवल PDF, JPG, PNG या WebP सार्वजनिक फाइल स्वीकार है');
  if (!Number.isFinite(file.size) || file.size <= 0 || file.size > 10 * 1024 * 1024) issues.push('फाइल 0 से अधिक और अधिकतम 10 MB होनी चाहिए');
  return issues;
}
