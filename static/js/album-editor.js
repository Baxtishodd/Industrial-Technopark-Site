function setupAlbumEditor() {
    const panel = document.getElementById('album-video-list');
    const form = panel?.closest('form') || document.getElementById('album_form');
    if (!form) return;
    form.addEventListener('loadedmetadata', event => {
        const player = event.target;
        if (player.tagName !== 'VIDEO' || !Number.isFinite(player.duration)) return;
        const target = form.elements[player.dataset.durationField];
        if (target) target.value = Math.round(player.duration);
    }, true);
    form.addEventListener('change', event => {
        const input = event.target;
        if (!input.name.endsWith('-video') || !input.files?.length) return;
        const preview = document.createElement('video');
        preview.hidden = true;
        preview.preload = 'metadata';
        preview.dataset.durationField = input.name.replace(/-video$/, '-duration_seconds');
        preview.src = URL.createObjectURL(input.files[0]);
        preview.onloadedmetadata = preview.onerror = () => {
            URL.revokeObjectURL(preview.src);
            preview.remove();
        };
        form.append(preview);
    });

    function setupVideo(row, field) {
        const heading = row.querySelector('h3,h4');
        const saved = Boolean(field(row, 'id')?.value);
        const file = field(row, 'video');
        if (!file) return;
        row.classList.add('clip-card');
        const title = field(row, 'title');
        const url = field(row, 'youtube_url');
        const toggle = document.createElement('button');
        toggle.type = 'button';
        toggle.className = 'clip-toggle';
        if (panel) heading.firstChild.textContent = '';
        heading.prepend(toggle);
        const controls = document.createElement('div');
        controls.className = 'clip-source';
        controls.innerHTML = '<button type="button">YouTube</button><button type="button">MP4</button><small></small>';
        heading.after(controls);
        const [youtube, mp4] = controls.querySelectorAll('button');
        const hasUrl = () => [url, field(row, 'youtube_url_ru'), field(row, 'youtube_url_en')].some(el => el.value);
        function updateTitle() {
            const label = title.value.trim() || file.files[0]?.name || url.value || (saved ? 'MP4 video' : 'Yangi video');
            toggle.textContent = label;
        }
        function source(local) {
            youtube.setAttribute('aria-pressed', !local);
            mp4.setAttribute('aria-pressed', local);
            row.querySelector('.field-video').hidden = !local;
            row.querySelectorAll('[class*="field-youtube_url"]').forEach(el => el.hidden = local);
            controls.querySelector('small').textContent = local
                ? 'MP4 fayl hajmi 100 MB gacha.'
                : 'UZ — asosiy havola. RU yoki EN bo‘sh bo‘lsa, UZ ishlatiladi.';
            updateTitle();
        }
        youtube.onclick = () => {
            if (file.files.length || (row.querySelector('.field-video a') && !row.querySelector('.field-video input[type=checkbox]')?.checked)) {
                alert('Avval MP4 faylini olib tashlang.');
                return;
            }
            source(false);
        };
        mp4.onclick = () => {
            if (hasUrl()) {
                alert('Avval YouTube havolalarini tozalang.');
                return;
            }
            source(true);
        };
        file.addEventListener('change', () => source(true));
        title.addEventListener('input', updateTitle);
        url.addEventListener('input', updateTitle);
        source(!hasUrl() && Boolean(file.files.length || row.querySelector('.field-video a, .field-video .errorlist, .field-video .form-error')));
        function expand(open) {
            row.classList.toggle('clip-folded', !open);
            toggle.setAttribute('aria-expanded', open);
        }
        expand(!saved || Boolean(row.querySelector('.errorlist,.form-error,.errors')));
        toggle.onclick = () => expand(row.classList.contains('clip-folded'));
        row.addEventListener('invalid', () => expand(true), true);
        if (panel && !saved) {
            const remove = document.createElement('button');
            remove.type = 'button';
            remove.className = 'clip-cancel';
            remove.textContent = 'Bekor qilish';
            remove.onclick = () => {
                field(row, 'DELETE').checked = true;
                row.querySelectorAll('input:not([type=hidden]):not([name$="-DELETE"])').forEach(input => input.disabled = true);
                row.hidden = true;
            };
            heading.append(remove);
            row.querySelector('.field-DELETE').hidden = true;
        }
    }

    function setupRows(kind, prefix) {
        const list = document.getElementById('album-' + kind + '-list') ||
            document.querySelector('#' + prefix + '-group ' + (kind === 'video' ? '.inline-related' : 'tbody'))?.parentElement;
        if (!list) return;
        const total = form.elements[prefix + '-TOTAL_FORMS'];
        const rows = () => [...list.querySelectorAll(panel ? ':scope > .panel-block' :
            (kind === 'video' ? '.inline-related:not(.empty-form)' : 'tr.form-row:not(.empty-form)'))];
        const field = (row, name) => row.querySelector('[name$="-' + name + '"]');
        const used = row => field(row, 'id')?.value || field(row, kind)?.files.length ||
            field(row, 'youtube_url')?.value || field(row, 'title')?.value;
        let dragging;
        function decorate(row) {
            if (!row || row.querySelector('.album-grip')) return;
            if (kind === 'video') setupVideo(row, field);
            const grip = document.createElement('span');
            grip.className = 'album-grip';
            grip.textContent = '⠿';
            grip.title = 'Tartibni o‘zgartirish';
            grip.style.cssText = 'cursor:grab;font-size:24px;padding:6px';
            grip.draggable = true;
            (row.querySelector('h3,h4,td') || row).prepend(grip);
            grip.ondragstart = event => {
                dragging = row;
                event.dataTransfer.setData('text/plain', 'album');
            };
            grip.ondragend = () => dragging = null;
            row.ondragover = event => { if (dragging) event.preventDefault(); };
            row.ondrop = event => {
                if (!dragging || dragging === row) return;
                event.preventDefault();
                if (rows().indexOf(dragging) < rows().indexOf(row)) row.after(dragging);
                else row.before(dragging);
                rows().filter(used).forEach((item, i) => field(item, 'order').value = i + 1);
                dragging = null;
            };
        }
        rows().forEach(decorate);
        function add() {
            if (panel) {
                const template = document.getElementById('album-' + kind + '-template');
                list.insertAdjacentHTML('beforeend', template.innerHTML.replaceAll('__prefix__', total.value));
                total.value = Number(total.value) + 1;
            } else {
                const before = total.value;
                list.querySelector('.add-row a')?.click();
                if (before === total.value) return;
            }
            const row = rows().at(-1);
            decorate(row);
            return row;
        }
        let bulk = document.getElementById('album-bulk-' + kind + 's');
        if (panel) {
            document.getElementById('album-add-' + kind).onclick = () => {
                const row = add();
                if (kind === 'video') field(row, 'title').focus();
            };
            if (kind === 'video') document.getElementById('pick-videos').onclick = () => bulk.click();
        }
        else {
            bulk = document.createElement('input');
            bulk.type = 'file';
            bulk.multiple = true;
            bulk.accept = kind === 'video' ? 'video/mp4,.mp4' : 'image/jpeg,image/png,image/webp,image/gif';
            const label = document.createElement('label');
            label.textContent = kind === 'video' ? 'Bir nechta MP4 tanlash (har biri 100 MB gacha) ' : 'Bir nechta rasm tanlash ';
            label.append(bulk);
            if (kind === 'video') {
                const actions = document.createElement('div');
                actions.className = 'clip-actions';
                const choose = document.createElement('button');
                choose.type = 'button';
                choose.textContent = 'Bir nechta MP4 tanlash';
                choose.onclick = () => bulk.click();
                bulk.hidden = true;
                actions.append(choose, bulk);
                list.querySelector('h2').after(actions);
                const attachAdd = () => {
                    const link = list.querySelector('.add-row a');
                    if (!link) return;
                    link.textContent = '+ Video qo‘shish';
                    actions.prepend(link.parentElement);
                };
                if (document.readyState === 'complete') attachAdd();
                else window.addEventListener('load', attachAdd, {once: true});
            } else document.getElementById(prefix + '-group').before(label);
            document.addEventListener('formset:added', event => {
                if (event.detail?.formsetName === prefix) decorate(event.target);
            });
        }
        bulk.onchange = () => {
            const files = [...bulk.files];
            bulk.value = '';
            if (files.some(file => file.size > (kind === 'video' ? 100 : 8) * 1024 ** 2)) {
                alert('Fayl hajmi ruxsat etilgan chegaradan oshdi.');
                return;
            }
            let order = Math.max(0, ...rows().map(row => Number(field(row, 'order').value)));
            for (const file of files) {
                const row = rows().find(item => !used(item) && !field(item, 'DELETE')?.checked) || add();
                if (!row) break;
                const transfer = new DataTransfer();
                transfer.items.add(file);
                field(row, kind).files = transfer.files;
                field(row, kind).dispatchEvent(new Event('change', {bubbles: true}));
                field(row, 'order').value = ++order;
            }
        };
    }
    setupRows('image', panel ? 'items' : 'images');
    setupRows('video', 'videos');

    form.addEventListener('change', async event => {
        const input = event.target;
        if (!input.name.endsWith('-youtube_url') || !input.value || !input.validity.valid) return;
        const title = form.elements[input.name.replace(/youtube_url$/, 'title')];
        if (!title || title.value) return;
        const url = input.value;
        if (!/^(www\.|m\.)?(youtube\.com|youtu\.be)$/.test(new URL(url).hostname)) return;
        try {
            const response = await fetch('https://www.youtube.com/oembed?format=json&url=' + encodeURIComponent(url),
                {referrerPolicy: 'no-referrer', credentials: 'omit'});
            if (!response.ok) return;
            const data = await response.json();
            if (!title.value && input.value === url) {
                title.value = data.title.slice(0, 255);
                title.dispatchEvent(new Event('input'));
            }
        } catch { /* The title can also be entered manually. */ }
    });
    if (!panel) return;
    form.addEventListener('submit', event => {
        if (event.defaultPrevented || ![...form.querySelectorAll('input[type=file]')].some(input => input.files.length)) return;
        event.preventDefault();
        const submit = form.querySelector('[type=submit]');
        if (submit.disabled) return;
        const status = document.createElement('output');
        submit.before(status);
        const req = new XMLHttpRequest();
        req.open('POST', form.action);
        req.upload.onprogress = e => {
            if (e.lengthComputable) status.textContent = 'Yuklanmoqda ' + Math.round(e.loaded * 100 / e.total) + '%';
        };
        req.onload = () => {
            if (req.status !== 200) return;
            if (req.responseURL !== location.href.split('#')[0]) location.assign(req.responseURL);
            else {
                document.open();
                document.write(req.responseText);
                document.close();
            }
        };
        req.onloadend = () => {
            if (req.status !== 200) {
                submit.disabled = false;
                status.textContent = 'Yuklashda xatolik. ' + req.status;
            }
        };
        const data = new FormData(form);
        submit.disabled = true;
        req.send(data);
    });
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', setupAlbumEditor);
else setupAlbumEditor();
