export const REQUEST_STATUSES = Object.freeze(['Pending','In Progress','Completed']);
export const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const namePattern = /^[\p{L}\p{M} .’'-]+$/u;
export function assistanceFields(values) {
 const name = String(values.name ?? '').trim().replace(/\s+/g,' ');
 const mobile = String(values.mobile ?? '').trim();
 const service = String(values.service ?? '').trim();
 if (!name || name.length > 80 || !namePattern.test(name) || !/\p{L}/u.test(name)) throw new Error('name');
 if (!/^[6-9][0-9]{9}$/.test(mobile)) throw new Error('mobile');
 if (!service || service.length > 100 || /[\u0000-\u001f\u007f<>]/.test(service) || /\d{10,}/.test(service)) throw new Error('service');
 return {student_name:name,mobile_number:mobile,form_name:service};
}
export function whatsappLink(phone, message) {
 if (!/^[6-9][0-9]{9}$/.test(String(phone))) return '';
 return 'https://wa.me/91'+phone+'?text='+encodeURIComponent(message);
}
export function nextRequestStatus(value) { return REQUEST_STATUSES.includes(value); }
