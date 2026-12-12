(function ($) {
    "use strict";

    // Spinner
    var spinner = function () {
        setTimeout(function () {
            if ($('#spinner').length > 0) {
                $('#spinner').removeClass('show');
            }
        }, 1);
    };
    spinner();

    const navbar = document.getElementById('navbarCollapse');
    if (navbar) {
        const pageLink = navbar.querySelector('.nav-link[aria-current="page"]');
        const sectionLinks = Array.from(navbar.querySelectorAll('.navbar-nav > a.nav-link')).filter(function (link) {
            return link.hash && link.origin === window.location.origin && link.pathname === window.location.pathname;
        });
        let activeLink = pageLink;

        const updateActiveLink = function () {
            const sectionLink = sectionLinks.find(function (link) {
                return link.hash === window.location.hash && link.search === window.location.search;
            });
            const nextLink = sectionLink || pageLink;
            if (activeLink === nextLink) return;

            if (activeLink) {
                activeLink.classList.remove('active');
                activeLink.removeAttribute('aria-current');
            }
            if (nextLink) {
                nextLink.classList.add('active');
                nextLink.setAttribute('aria-current', sectionLink ? 'location' : 'page');
            }
            activeLink = nextLink;
        };

        updateActiveLink();
        window.addEventListener('hashchange', updateActiveLink);
    }

    const searchModal = document.getElementById('searchModal');
    if (searchModal) {
        const searchInput = searchModal.querySelector('input[type="search"]');
        const examples = searchModal.querySelector('#site-search-examples');
        const updateExamples = function () {
            examples.hidden = searchInput.value.trim().length > 0;
        };
        searchInput.addEventListener('input', updateExamples);
        searchModal.addEventListener('shown.bs.modal', function () {
            updateExamples();
            searchInput.focus();
        });
    }

    // Initiate the wowjs
    new WOW().init();


    // Sticky Navbar
    $(window).scroll(function () {
        if ($(this).scrollTop() > 45) {
            $('.navbar').addClass('sticky-top shadow-sm');
        } else {
            $('.navbar').removeClass('sticky-top shadow-sm');
        }
    });
    
    // Dropdown on mouse hover
    const $dropdown = $(".dropdown").not(".site-language-switch");
    const $dropdownToggle = $(".dropdown-toggle");
    const $dropdownMenu = $(".dropdown-menu");
    const showClass = "show";
    
    $(window).on("load resize", function() {
        if (this.matchMedia("(min-width: 992px)").matches) {
            $dropdown.hover(
            function() {
                const $this = $(this);
                $this.addClass(showClass);
                $this.find($dropdownToggle).attr("aria-expanded", "true");
                $this.find($dropdownMenu).addClass(showClass);
            },
            function() {
                const $this = $(this);
                $this.removeClass(showClass);
                $this.find($dropdownToggle).attr("aria-expanded", "false");
                $this.find($dropdownMenu).removeClass(showClass);
            }
            );
        } else {
            $dropdown.off("mouseenter mouseleave");
        }
    });


    // Facts counter
    if ($.fn.counterUp) {
        $('[data-toggle="counter-up"]').counterUp({
            delay: 10,
            time: 2000
        });
    }
    
    
    // Back to top button
    $(window).scroll(function () {
        if ($(this).scrollTop() > 100) {
            $('.back-to-top').fadeIn('slow');
        } else {
            $('.back-to-top').fadeOut('slow');
        }
    });
    $('.back-to-top').click(function () {
        $('html, body').animate({scrollTop: 0}, 1500, 'easeInOutExpo');
        return false;
    });


    // Testimonials carousel
    $(".testimonial-carousel").owlCarousel({
        autoplay: true,
        smartSpeed: 1500,
        dots: true,
        loop: true,
        center: true,
        responsive: {
            0:{
                items:1
            },
            576:{
                items:1
            },
            768:{
                items:2
            },
            992:{
                items:3
            }
        }
    });


    // Vendor carousel
    $('.vendor-carousel').owlCarousel({
        loop: true,
        margin: 45,
        dots: false,
        loop: true,
        autoplay: true,
        smartSpeed: 1000,
        responsive: {
            0:{
                items:2
            },
            576:{
                items:4
            },
            768:{
                items:6
            },
            992:{
                items:8
            }
        }
    });
    
})(jQuery);

