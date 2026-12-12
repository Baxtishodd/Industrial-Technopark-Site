(() => {
    const filters = document.querySelectorAll('.album-filters button');
    const groups = document.querySelectorAll('.album-grid');
    filters.forEach(button => button.addEventListener('click', () => {
        const filter = button.dataset.filter;
        filters.forEach(tab => tab.setAttribute('aria-pressed', tab === button));
        groups.forEach(group => {
            group.hidden = filter !== 'all' && group.dataset.group !== filter;
        });
    }));

    const viewer = document.querySelector('#album-viewer');
    if (!viewer?.querySelector('.album-strip')) return;
    const stage = viewer.querySelector('.album-stage');
    const steps = viewer.querySelectorAll('[data-step]');
    let items = [];
    let index = 0;

    const strip = viewer.querySelector('.album-strip');
    const zoom = viewer.querySelector('[data-zoom]');
    const slides = viewer.querySelector('[data-slides]');
    const download = viewer.querySelector('[data-download]');
    const fullscreen = viewer.querySelector('[data-full]');
    let timer;
    function stopSlides() {
        clearInterval(timer);
        timer = null;
        slides.textContent = '▶';
    }
    slides.onclick = () => {
        if (timer) return stopSlides();
        slides.textContent = 'Ⅱ';
        timer = setInterval(() => {
            let next = (index + 1) % items.length;
            while (!items[next].dataset.photo) next = (next + 1) % items.length;
            show(next);
        }, 4000);
    };
    zoom.onclick = () => stage.classList.toggle('zoomed');
    fullscreen.hidden = !document.fullscreenEnabled;
    fullscreen.onclick = () => stage.requestFullscreen().catch(() => {});
    viewer.querySelector('[data-share]').onclick = async () => {
        const url = new URL(location.href);
        url.hash = items[index].id;
        try {
            if (navigator.share) await navigator.share({url: url.href});
            else {
                await navigator.clipboard.writeText(url.href);
                const button = viewer.querySelector('[data-share]');
                button.textContent = '✓';
                setTimeout(() => button.textContent = '↗', 1500);
            }
        } catch (error) {
            if (error.name !== 'AbortError') window.prompt('URL', url.href);
        }
    };

    function clearStage() {
        stage.querySelector('video')?.pause();
        stage.replaceChildren();
        stage.classList.remove('zoomed');
    }

    function show(position) {
        clearStage();
        index = (position + items.length) % items.length;
        const item = items[index];
        const { photo, youtubeId, video } = item.dataset;
        viewer.querySelector('[aria-live]').textContent = (index + 1) + ' / ' + items.length;
        if (!photo) stopSlides();
        zoom.hidden = download.hidden = !photo;
        slides.hidden = !photo || items.filter(el => el.dataset.photo).length < 2;
        [...strip.children].forEach((button, i) => button.setAttribute('aria-current', i === index));
        strip.children[index]?.scrollIntoView({block: 'nearest', inline: 'nearest'});
        if (photo) {
            download.href = photo;
            const image = new Image();
            image.alt = item.querySelector('img').alt;
            image.src = photo;
            stage.append(image);
        } else if (youtubeId) {
            const frame = document.createElement('iframe');
            frame.referrerPolicy = 'strict-origin-when-cross-origin';
            frame.title = item.getAttribute('aria-label');
            frame.allow = 'autoplay; encrypted-media; picture-in-picture';
            frame.allowFullscreen = true;
            frame.src = 'https://www.youtube-nocookie.com/embed/' + youtubeId + '?autoplay=1';
            stage.append(frame);
        } else {
            const player = document.createElement('video');
            player.controls = player.autoplay = player.playsInline = true;
            player.src = video;
            stage.append(player);
        }
    }

    document.querySelectorAll('.album-item').forEach(item => {
        item.addEventListener('click', () => {
            items = [...document.querySelectorAll('.album-grid:not([hidden]) .album-item')];
            steps.forEach(button => button.hidden = items.length < 2);
            strip.replaceChildren();
            if (items.length > 1) items.forEach((entry, i) => {
                const thumb = document.createElement('button');
                thumb.type = 'button';
                thumb.setAttribute('aria-label', String(i + 1));
                const preview = entry.querySelector('img');
                if (preview) {
                    const copy = preview.cloneNode();
                    copy.sizes = '72px';
                    thumb.append(copy);
                } else thumb.textContent = '▶';
                thumb.onclick = () => show(i);
                strip.append(thumb);
            });
            viewer.showModal();
            show(items.indexOf(item));
        });
    });
    steps.forEach(button => button.addEventListener('click', () => show(index + Number(button.dataset.step))));
    viewer.querySelector('[data-close]').addEventListener('click', () => viewer.close());
    viewer.addEventListener('close', () => {
        stopSlides();
        clearStage();
        strip.replaceChildren();
        if (/^#(photo|video)-[0-9]+$/.test(location.hash)) history.replaceState(null, '', location.pathname + location.search);
    });
    viewer.addEventListener('click', event => {
        if (event.target === viewer) viewer.close();
    });
    viewer.addEventListener('keydown', event => {
        if (items.length < 2 || event.target.tagName === 'VIDEO') return;
        if (event.key === 'ArrowLeft') show(index - 1);
        if (event.key === 'ArrowRight') show(index + 1);
    });
    let start;
    viewer.addEventListener('touchstart', event => {
        start = event.touches.length === 1 ? event.touches[0] : null;
    });
    viewer.addEventListener('touchend', event => {
        if (!start || items.length < 2 || stage.classList.contains('zoomed')) return;
        const dx = event.changedTouches[0].clientX - start.clientX;
        const dy = event.changedTouches[0].clientY - start.clientY;
        if (Math.abs(dx) > 55 && Math.abs(dx) > Math.abs(dy)) show(index - Math.sign(dx));
        start = null;
    });
    function duration(badge, seconds) {
        if (!Number.isFinite(seconds) || seconds < 1) return;
        badge.textContent = Math.floor(seconds / 60) + ':' + String(Math.floor(seconds % 60)).padStart(2, '0');
        badge.hidden = false;
    }
    document.querySelectorAll('[data-seconds]').forEach(el => duration(el, Number(el.dataset.seconds)));
    const observer = new IntersectionObserver(entries => {
        for (const entry of entries) {
            if (!entry.isIntersecting) continue;
            const video = entry.target;
            observer.unobserve(video);
            video.onloadedmetadata = () => {
                duration(video.parentElement.querySelector('[data-seconds]'), video.duration);
                if (video.videoHeight > video.videoWidth) video.style.objectFit = 'contain';
            };
            video.src = video.dataset.preview;
        }
    }, {rootMargin: '250px'});
    document.querySelectorAll('[data-preview]').forEach(video => observer.observe(video));
    document.querySelectorAll('[data-fallback]').forEach(image => {
        function check() {
            if (image.naturalWidth >= 200 || !image.dataset.fallback) return;
            image.src = image.dataset.fallback;
            delete image.dataset.fallback;
        }
        image.onload = image.onerror = check;
        if (image.complete) check();
    });
    function openLinkedItem() {
        if (!viewer.open) document.getElementById(location.hash.slice(1))?.closest('.album-item')?.click();
    }
    window.addEventListener('hashchange', openLinkedItem);
    openLinkedItem();
})();
