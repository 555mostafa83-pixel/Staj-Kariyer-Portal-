(() => {
    const boxes = document.querySelectorAll('.schedule');
    if (!boxes.length || !window.HTMLDialogElement) return;
    const lang = document.documentElement.lang;
    const [locale, prompt, prev, next, clear, today, close, invalid] = {
        tr: ['tr-TR', 'Tarih seçin', 'Önceki ay', 'Sonraki ay', 'Temizle', 'Bugün', 'Kapat', 'Geçerli bir tarih seçin.'],
        en: ['en-GB', 'Select date', 'Previous month', 'Next month', 'Clear', 'Today', 'Close', 'Choose a valid date.'],
        ar: ['ar-EG-u-ca-gregory-nu-arab', 'اختر التاريخ', 'الشهر السابق', 'الشهر التالي', 'مسح', 'اليوم', 'إغلاق', 'اختر تاريخاً صالحاً.']
    }[lang];
    const formatter = options => new Intl.DateTimeFormat(locale, {timeZone: 'UTC', ...options});
    const full = formatter({day: 'numeric', month: 'long', year: 'numeric'});
    const month = formatter({month: 'long', year: 'numeric'});
    const weekday = formatter({weekday: 'short'});
    const digits = new Intl.NumberFormat(locale, {useGrouping: false});
    const iso = date => date.toISOString().slice(0, 10);
    const now = () => new Intl.DateTimeFormat('sv-SE', {timeZone: 'Europe/Istanbul'}).format(new Date());
    const dialog = document.createElement('dialog');
    dialog.className = 'schedule-calendar';
    dialog.setAttribute('aria-labelledby', 'calendar-caption');
    dialog.innerHTML = `
        <header><button aria-label="${prev}">${lang === 'ar' ? '›' : '‹'}</button>
        <strong id="calendar-caption" aria-live="polite"></strong>
        <button aria-label="${next}">${lang === 'ar' ? '‹' : '›'}</button></header>
        <div class="date-grid"></div>
        <footer><button>${clear}</button><button>${today}</button><button>${close}</button></footer>`;
    document.body.append(dialog);
    const grid = dialog.querySelector('.date-grid');
    const [back, forward, reset, current, cancel] = dialog.querySelectorAll('button');
    let active, cursor;
    function choose(value) {
        active.value = value;
        active.dispatchEvent(new Event('input', {bubbles: true}));
        active.dispatchEvent(new Event('change', {bubbles: true}));
        dialog.close();
    }
    function render() {
        dialog.querySelector('strong').textContent = month.format(cursor);
        grid.replaceChildren();
        const offset = {ar: 6, tr: 1, en: 1}[lang];
        for (let i = 0; i < 7; i++) {
            const label = document.createElement('span');
            label.textContent = weekday.format(Date.UTC(2023, 0, 1 + offset + i));
            grid.append(label);
        }
        const day = new Date(cursor);
        const todayISO = now();
        current.disabled = todayISO < active.min;
        while (day.getUTCMonth() === cursor.getUTCMonth()) {
            const value = iso(day);
            const button = document.createElement('button');
            if (day.getUTCDate() === 1) button.style.gridColumnStart = (day.getUTCDay() - offset + 7) % 7 + 1;
            button.textContent = digits.format(day.getUTCDate());
            button.setAttribute('aria-label', full.format(day));
            button.setAttribute('aria-pressed', String(value === active.value));
            if (value === todayISO) button.setAttribute('aria-current', 'date');
            button.disabled = value < active.min;
            button.onclick = () => choose(value);
            grid.append(button);
            day.setUTCDate(day.getUTCDate() + 1);
        }
    }
    back.onclick = () => { cursor.setUTCMonth(cursor.getUTCMonth() - 1); render(); };
    forward.onclick = () => { cursor.setUTCMonth(cursor.getUTCMonth() + 1); render(); };
    reset.onclick = () => choose('');
    current.onclick = () => choose(now());
    cancel.onclick = () => dialog.close();
    for (const box of boxes) {
        const form = box.closest('form');
        const fields = [...box.querySelectorAll('input[type=date]')];
        const [start, deadline, first, last] = fields;
        const output = box.querySelector('output');
        const buttons = fields.map(input => {
            const button = document.createElement('button');
            button.type = 'button';
            button.className = 'form-control-custom date-trigger';
            button.setAttribute('aria-haspopup', 'dialog');
            const label = input.closest('label');
            const caption = label.textContent.trim();
            input.hidden = true;
            label.after(input);
            label.append(button);
            button.onclick = () => {
                active = input;
                cursor = new Date(input.value && input.value >= input.min ? input.value : input.min || now());
                cursor.setUTCDate(1);
                render();
                dialog.showModal();
                grid.querySelector('[aria-pressed=true]:enabled, [aria-current]:enabled')?.focus();
            };
            input.addEventListener('invalid', event => {
                event.preventDefault();
                button.setAttribute('aria-invalid', 'true');
                output.textContent = invalid;
                if (fields.find(f => !f.validity.valid) === input) button.focus();
            });
            return {button, caption};
        });
        function refresh() {
            const internship = (form.elements.job_type?.value || box.dataset.type) === 'internship';
            first.disabled = last.disabled = !internship;
            first.required = last.required = internship;
            start.required = deadline.required = internship || !!start.value || !!deadline.value;
            deadline.min = start.value;
            first.min = deadline.value;
            last.min = first.value;
            fields.forEach((input, i) => {
                const {button, caption} = buttons[i];
                button.closest('label').hidden = input.disabled;
                button.textContent = input.value ? full.format(input.valueAsDate) : prompt;
                button.setAttribute('aria-label', caption + ' · ' + button.textContent);
                button.setAttribute('aria-invalid', String(!!input.value && !input.validity.valid));
            });
            const days = (last.valueAsNumber - first.valueAsNumber) / 86400000 + 1;
            output.textContent = internship && days > 0 ? output.dataset.label + ' · ' + digits.format(days) : '';
        }
        form.addEventListener('input', refresh);
        refresh();
    }
})();
