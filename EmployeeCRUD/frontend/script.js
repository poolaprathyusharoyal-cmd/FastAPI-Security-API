(() => {
  let credentials = null;
  let employees = [];
  let editingId = null;
  let deletingId = null;
  let registrationTimer = null;
  let navigationVersion = 0;
  let busy = false;
  const money = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 2 });
  const icons = () => globalThis.lucide?.createIcons();
  const byId = (id) => document.getElementById(id);

  function notice(message, success = false, target = 'notice') {
    const element = byId(target);
    if (!element) return;
    element.textContent = message;
    element.className = `notice${success ? ' success' : ''}`;
    element.hidden = !message;
  }

  async function api(path, options = {}, protectedRequest = true) {
    const headers = { ...options.headers };
    if (options.body) headers['Content-Type'] = 'application/json';
    if (protectedRequest) {
      if (!credentials) throw new Error('Please sign in to continue.');
      headers.Authorization = `Basic ${btoa(`${credentials.username}:${credentials.password}`)}`;
    }
    const response = await fetch(path, { ...options, headers, cache: 'no-store', credentials: 'omit' });
    if (response.status === 401) {
      const wasDashboard = document.body.dataset.page === 'dashboard';
      clearSession();
      if (wasDashboard) await navigate('/index.html', true, 'Your session has ended. Please sign in again.');
      throw new Error('Invalid credentials');
    }
    const data = response.status === 204 ? null : await response.json();
    if (!response.ok) {
      const detail = Array.isArray(data.detail) ? data.detail.map((item) => `${item.loc.at(-1)}: ${item.msg}`).join('. ') : data.detail;
      throw new Error(detail || 'Something went wrong. Please try again.');
    }
    return data;
  }

  function clearSession() {
    if (credentials) credentials.password = '';
    credentials = null;
    employees = [];
    editingId = null;
    deletingId = null;
    document.querySelectorAll('input[type="password"]').forEach((input) => { input.value = ''; });
    document.querySelectorAll('dialog[open]').forEach((dialog) => dialog.close());
  }

  async function navigate(path, replace = false, message = '', success = false) {
    clearTimeout(registrationTimer);
    if (path === '/dashboard.html' && !credentials) path = '/index.html';
    const version = ++navigationVersion;
    try {
      const response = await fetch(path, { cache: 'no-store', credentials: 'omit' });
      if (!response.ok) throw new Error('Could not open this page. Please try again.');
      const html = await response.text();
      if (version !== navigationVersion) return;
      const next = new DOMParser().parseFromString(html, 'text/html');
      document.title = next.title;
      document.body.replaceWith(next.body);
      history[replace ? 'replaceState' : 'pushState']({}, '', path);
      busy = false;
      await initialize();
      if (message) notice(message, success);
    } catch (error) {
      notice(error.message);
    }
  }

  function pending(form, value) {
    form.querySelector('button[type="submit"]').disabled = value;
    form.setAttribute('aria-busy', String(value));
  }

  async function register(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const fullName = values.get('full_name').trim();
    const password = values.get('password');
    if (!fullName) return notice('Full name is required');
    if (!/^[\x21-\x7e]+$/.test(password)) return notice('Use visible English letters, numbers or symbols for your password (no spaces).');
    if (password !== values.get('confirm_password')) return notice('Passwords do not match');
    pending(form, true);
    notice('');
    try {
      const data = await api('/register', { method: 'POST', body: JSON.stringify({ full_name: fullName, username: values.get('username'), password }) }, false);
      form.reset();
      notice(data.message, true);
      registrationTimer = setTimeout(() => navigate('/index.html', true, data.message, true), 1800);
    } catch (error) {
      notice(error.message);
      pending(form, false);
    }
  }

  async function login(event) {
    event.preventDefault();
    const form = event.currentTarget;
    pending(form, true);
    const values = new FormData(form);
    credentials = { username: values.get('username'), password: values.get('password') };
    notice('');
    try {
      employees = await api('/employees');
      form.reset();
      await navigate('/dashboard.html');
    } catch (error) {
      clearSession();
      notice(error.message);
      pending(form, false);
    }
  }

  function initials(name) {
    return name.trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join('').toUpperCase();
  }

  function cell(text, tag = 'td', className = '') {
    const element = document.createElement(tag);
    element.textContent = text;
    element.className = className;
    return element;
  }

  function rowButton(icon, label, action, id) {
    const button = document.createElement('button');
    button.className = `icon-button ${action}-button`;
    button.title = label;
    button.setAttribute('aria-label', label);
    button.dataset.action = action;
    button.dataset.id = id;
    const symbol = document.createElement('i');
    symbol.dataset.lucide = icon;
    button.append(symbol);
    return button;
  }

  function renderEmployees() {
    if (document.body.dataset.page !== 'dashboard' || !credentials) return;
    const query = byId('search').value.toLowerCase().trim();
    const filtered = employees.filter((employee) => Object.values(employee).some((value) => String(value).toLowerCase().includes(query)));
    byId('total-count').textContent = employees.length;
    byId('nav-count').textContent = employees.length;
    byId('table-count').textContent = employees.length;
    byId('designation-count').textContent = new Set(employees.map((employee) => employee.designation.toLowerCase())).size;
    byId('average-salary').textContent = money.format(employees.length ? employees.reduce((sum, employee) => sum + employee.salary, 0) / employees.length : 0);
    const rows = byId('employee-rows');
    rows.replaceChildren();
    filtered.forEach((employee, index) => {
      const row = document.createElement('tr');
      const identityCell = cell('');
      const identity = cell('', 'div', 'employee-cell');
      const avatar = cell(initials(employee.name), 'span', 'avatar');
      const tones = [['#edf1e9', '#6f855b'], ['#f9eddf', '#b08a55'], ['#e9edf8', '#7889b7'], ['#f5e9ee', '#b67c96']];
      [avatar.style.backgroundColor, avatar.style.color] = tones[index % tones.length];
      const name = document.createElement('div');
      name.append(cell(employee.name, 'strong'), cell(employee.email, 'small'));
      identity.append(avatar, name);
      identityCell.append(identity);
      const designationCell = cell('');
      designationCell.append(cell(employee.designation, 'span', 'role-tag'));
      const actionsCell = cell('');
      const actions = cell('', 'div', 'row-actions');
      actions.append(rowButton('square-pen', `Edit ${employee.name}`, 'edit', employee.id), rowButton('trash-2', `Delete ${employee.name}`, 'delete', employee.id));
      actionsCell.append(actions);
      row.append(identityCell, designationCell, cell(employee.age), cell(money.format(employee.salary)), actionsCell);
      rows.append(row);
    });
    byId('empty-state').hidden = filtered.length !== 0;
    byId('empty-state').querySelector('h3').textContent = query ? 'No matching employees' : 'No employees yet';
    byId('empty-state').querySelector('p').textContent = query ? 'Try another name, email or designation.' : 'Your next great team starts with one person.';
    byId('empty-add').hidden = Boolean(query);
    byId('result-count').textContent = `Showing ${filtered.length} of ${employees.length} employees`;
    icons();
  }

  async function refreshEmployees() {
    const button = byId('refresh');
    const session = credentials;
    button.disabled = true;
    try {
      const records = await api('/employees');
      if (credentials !== session) return;
      employees = records;
      renderEmployees();
    } finally {
      button.disabled = false;
    }
  }

  async function openEmployee(id = null) {
    if (busy) return;
    busy = true;
    const session = credentials;
    try {
      const employee = id === null ? null : await api(`/employees/${id}`);
      if (credentials !== session || !credentials) return;
      const form = byId('employee-form');
      form.reset();
      editingId = id;
      notice('', false, 'form-notice');
      byId('employee-dialog-title').textContent = id === null ? 'Add employee' : 'Edit employee';
      byId('employee-submit-label').textContent = id === null ? 'Add employee' : 'Save changes';
      if (employee) Object.entries(employee).forEach(([name, value]) => { if (form.elements.namedItem(name)) form.elements.namedItem(name).value = value; });
      byId('employee-dialog').showModal();
    } catch (error) {
      notice(error.message);
    } finally {
      busy = false;
    }
  }

  async function saveEmployee(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const employee = { name: values.get('name').trim(), email: values.get('email').trim(), designation: values.get('designation').trim(), age: Number(values.get('age')), salary: Number(values.get('salary')) };
    if (!employee.name || !employee.designation) return notice('Name and designation are required', false, 'form-notice');
    pending(form, true);
    try {
      const created = editingId === null;
      const saved = await api(created ? '/employees' : `/employees/${editingId}`, { method: created ? 'POST' : 'PUT', body: JSON.stringify(employee) });
      if (!credentials) return;
      if (created) employees.push(saved);
      else employees = employees.map((record) => record.id === saved.id ? saved : record);
      byId('employee-dialog').close();
      renderEmployees();
      notice(created ? 'Employee added successfully.' : 'Employee updated successfully.', true);
    } catch (error) {
      notice(error.message, false, 'form-notice');
    } finally {
      pending(form, false);
    }
  }

  async function deleteEmployee() {
    const button = byId('confirm-delete');
    button.disabled = true;
    try {
      await api(`/employees/${deletingId}`, { method: 'DELETE' });
      if (!credentials) return;
      employees = employees.filter((employee) => employee.id !== deletingId);
      deletingId = null;
      byId('delete-dialog').close();
      renderEmployees();
      notice('Employee deleted successfully.', true);
    } catch (error) {
      notice(error.message, false, 'delete-notice');
    } finally {
      button.disabled = false;
    }
  }

  async function initialize() {
    icons();
    const currentPage = document.body.dataset.page;
    document.querySelectorAll('[data-nav]').forEach((link) => link.addEventListener('click', (event) => {
      event.preventDefault();
      navigate(new URL(link.href).pathname);
    }));
    document.querySelectorAll('.password-toggle').forEach((button) => button.addEventListener('click', () => {
      const input = button.parentElement.querySelector('input');
      input.type = input.type === 'password' ? 'text' : 'password';
      button.title = input.type === 'password' ? 'Show password' : 'Hide password';
      button.setAttribute('aria-label', button.title);
      button.replaceChildren();
      const icon = document.createElement('i');
      icon.dataset.lucide = input.type === 'password' ? 'eye' : 'eye-off';
      button.append(icon);
      icons();
    }));
    if (currentPage === 'register') byId('register-form').addEventListener('submit', register);
    if (currentPage === 'login') byId('login-form').addEventListener('submit', login);
    if (currentPage !== 'dashboard') return;
    if (!credentials) {
      await navigate('/index.html', true);
      return;
    }
    document.body.classList.remove('dashboard-loading');
    byId('profile-name').textContent = credentials.username;
    byId('profile-initial').textContent = initials(credentials.username);
    byId('welcome').textContent = `Welcome back, ${credentials.username}`;
    byId('logout').addEventListener('click', () => {
      clearSession();
      document.body.classList.add('dashboard-loading');
      navigate('/index.html', true, 'You have been logged out.', true);
    });
    byId('add-employee').addEventListener('click', () => openEmployee());
    byId('empty-add').addEventListener('click', () => openEmployee());
    byId('search').addEventListener('input', renderEmployees);
    byId('refresh').addEventListener('click', async () => {
      notice('');
      try { await refreshEmployees(); } catch (error) { notice(error.message); }
    });
    byId('employee-form').addEventListener('submit', saveEmployee);
    byId('confirm-delete').addEventListener('click', deleteEmployee);
    document.querySelectorAll('[data-close]').forEach((button) => button.addEventListener('click', () => button.closest('dialog').close()));
    byId('employee-rows').addEventListener('click', (event) => {
      const button = event.target.closest('button[data-action]');
      if (!button) return;
      const id = Number(button.dataset.id);
      if (button.dataset.action === 'edit') return openEmployee(id);
      deletingId = id;
      const employee = employees.find((record) => record.id === id);
      byId('delete-description').textContent = `This will permanently remove ${employee.name} from the employee directory. This action cannot be undone.`;
      notice('', false, 'delete-notice');
      byId('delete-dialog').showModal();
    });
    renderEmployees();
  }

  addEventListener('popstate', () => navigate(location.pathname, true));
  addEventListener('pagehide', () => clearSession());
  addEventListener('pageshow', (event) => { if (event.persisted) { clearSession(); navigate('/index.html', true); } });
  initialize();
})();