// Both forms remain usable without JavaScript via the noscript fallback.
const tabs = document.querySelectorAll('.auth-tabs a');
function selectForm(hash) {
  const target = hash === '#create-account' ? hash : '#sign-in';
  document.querySelectorAll('.form-section').forEach(section => {
    section.hidden = '#' + section.id !== target;
  });
  tabs.forEach(tab => {
    const active = tab.hash === target;
    tab.classList.toggle('active', active);
    if (active) tab.setAttribute('aria-current', 'location');
    else tab.removeAttribute('aria-current');
  });
}
window.addEventListener('hashchange', () => selectForm(location.hash));
if (location.hash) selectForm(location.hash);
else {
  const active = document.querySelector('.auth-tabs a.active');
  if (active) selectForm(active.hash);
}
const password = document.getElementById('r_password');
const confirmation = document.getElementById('r_confirm');
if (password && confirmation) {
  const validate = () => confirmation.setCustomValidity(
    confirmation.value && confirmation.value !== password.value ? 'Your passwords do not match.' : ''
  );
  password.addEventListener('input', validate);
  confirmation.addEventListener('input', validate);
}
