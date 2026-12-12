// Capture non-bubbling failures, including images added by "Load more".
document.addEventListener('error', event => {
    const image = event.target;
    if (!image.matches?.('img[data-gallery-preview]')) return;
    image.removeAttribute('data-gallery-preview');
    image.removeAttribute('srcset');
    image.removeAttribute('sizes');
}, true);
