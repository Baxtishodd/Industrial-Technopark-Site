const more = document.querySelector('#album-more');
more?.addEventListener('click', async event => {
    event.preventDefault();
    if (more.hasAttribute('aria-busy')) return;
    more.setAttribute('aria-busy', 'true');
    try {
        const response = await fetch(more.href);
        if (!response.ok) throw Error();
        const page = new DOMParser().parseFromString(await response.text(), 'text/html');
        document.querySelector('#album-results').append(...page.querySelector('#album-results').children);
        const next = page.querySelector('#album-more');
        if (next) more.href = next.href;
        else more.remove();
    } catch {
        location.assign(more.href);
    } finally {
        more.removeAttribute('aria-busy');
    }
});
