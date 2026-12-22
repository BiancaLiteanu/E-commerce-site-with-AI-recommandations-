document.addEventListener("DOMContentLoaded", () => {
    requestCategories();
    setupSearch();
    // Daca userul e logat, aratam recomandari personalizate; altfel produse generice
    if (typeof LOGGED_IN_USER_ID !== 'undefined' && LOGGED_IN_USER_ID !== null) {
        fetchRecommendations(LOGGED_IN_USER_ID);
    } else {
        fetchProducts('Woman', 'Dresses');
    }

    // Initialize Cart Logic & Modal Handlers
    updateCartBadge();
    setupModalHandlers();
});
const IMAGE_MODEL_SUBCATEGORIES = {
    'man': ["T-Shirts", "Shirts", "Pants", "Jackets", "Coats", "Sweaters", "Blazers", "Shoes", "Accessories"],
    'men': ["T-Shirts", "Shirts", "Pants", "Jackets", "Coats", "Sweaters", "Blazers", "Shoes", "Accessories"],
    'woman': ["T-Shirts", "Shirts", "Pants", "Dresses", "Skirts", "Jackets", "Coats", "Sweaters", "Blazers", "Shoes", "Accessories"],
    'women': ["T-Shirts", "Shirts", "Pants", "Dresses", "Skirts", "Jackets", "Coats", "Sweaters", "Blazers", "Shoes", "Accessories"],
    'kid': ["T-Shirts", "Shirts", "Pants", "Dresses", "Jackets", "Sweaters", "Shoes", "Accessories"],
    'kids': ["T-Shirts", "Shirts", "Pants", "Dresses", "Jackets", "Sweaters", "Shoes", "Accessories"],
    'boy': ["T-Shirts", "Shirts", "Pants", "Dresses", "Jackets", "Sweaters", "Shoes", "Accessories"],
    'girl': ["T-Shirts", "Shirts", "Pants", "Dresses", "Jackets", "Sweaters", "Shoes", "Accessories"],
    'baby': ["T-Shirts", "Shirts", "Pants", "Dresses", "Jackets", "Sweaters", "Shoes", "Accessories"]
};

const CATEGORIES = ["Man", "Woman", "Kid"];

function requestCategories() {
    const nav = document.querySelector('.navigation');
    const ul = document.createElement('ul');
    
    CATEGORIES.forEach(cat => {
        const li = document.createElement('li');
        li.className = 'nav-item ' + cat;

        const span = document.createElement('span');
        span.textContent = cat;
        li.appendChild(span);

        li.addEventListener('click', getCategoryProducts);

        const subcats = IMAGE_MODEL_SUBCATEGORIES[cat.toLowerCase()];
        if (subcats && subcats.length > 0) {
            const subContainer = document.createElement('div');
            subContainer.className = 'subcategories hidden';

            const subUl = document.createElement('ul');
            subUl.className = 'subcategories-inner';

            subcats.forEach(sub => {
                const subLi = document.createElement('li');
                subLi.textContent = sub;
                subLi.className = 'subcat-item';
                subLi.addEventListener('click', (e) => {
                    e.stopPropagation();
                    console.log("Subcategory clicked:", sub);
                    fetchProducts(cat, sub);
                });
                subUl.appendChild(subLi);
            });
            subContainer.appendChild(subUl);
            li.appendChild(subContainer);

            li.addEventListener('mouseenter', () => subContainer.classList.remove('hidden'));
            li.addEventListener('mouseleave', () => subContainer.classList.add('hidden'));
        } else {
            // Make the category itself click-able if there are no subcategories
            li.addEventListener('click', (e) => {
                e.stopPropagation();
                console.log("Category clicked:", cat);
                fetchProducts(cat, '');
            });
        }

        ul.appendChild(li);
    });
    
    nav.append(ul);
}

function getCategoryProducts() {
    console.log("cate clicked");
}

function fetchProducts(category, subcategory) {
    fetch(`http://localhost/user/backend/products.php?category=${encodeURIComponent(category)}&subcategory=${encodeURIComponent(subcategory)}`)
        .then(res => res.json())
        .then(data => {
            console.log("Fetched Products:", data);
            renderProducts(data.products, category, subcategory);
        })
        .catch(err => console.error(err));
}

function fetchRecommendations(userId) {
    fetch(`http://localhost/user/backend/recommendations.php?user_id=${userId}`)
        .then(res => res.json())
        .then(data => {
            console.log("Fetched Recommendations:", data);
            if (data.type === 'personalized') {
                renderProducts(data.products, 'Recommended for You', 'Based on your activity');
            } else {
                renderProducts(data.products, 'Featured', 'Woman - Dresses');
            }
        })
        .catch(err => console.error(err));
}

function renderProducts(products, category, subcategory) {
    let container = document.getElementById('products-container');
    if (!container) {
        container = document.createElement('section');
        container.id = 'products-container';
        container.className = 'products-container';
        document.querySelector('main').appendChild(container);
    }
    
    container.innerHTML = `<h2>${category} - ${subcategory}</h2>`;
    
    if (!products || products.length === 0) {
        container.innerHTML += '<p>No products found for this subcategory.</p>';
        return;
    }
    
    const grid = document.createElement('div');
    grid.className = 'products-grid';
    
    products.forEach(prod => {
        const card = document.createElement('div');
        card.className = 'product-card';
        
        let imgSrc = '';
        try {
            const imagesArr = JSON.parse(prod.images);
            if (imagesArr && imagesArr.length > 0) {
                imgSrc = imagesArr[0];
            }
        } catch(e) {
            if (typeof prod.images === 'string') {
                const match = prod.images.match(/"([^"]+\.(?:jpg|jpeg|png|webp|gif))"/i);
                if (match && match[1]) {
                    imgSrc = match[1];
                } else {
                    imgSrc = prod.images;
                }
            } else {
                imgSrc = prod.images || '';
            }
        }
        
        if (imgSrc) {
             imgSrc = imgSrc.replace(/\\/g, '/');
             if (!imgSrc.startsWith('http')) {
                  if(imgSrc.startsWith('/')) imgSrc = imgSrc.substring(1);
                  // Ensure local paths are encoded properly (spaces, special chars)
                  imgSrc = `http://localhost/${encodeURI(imgSrc)}`;
             }
        }

        const img = document.createElement('img');
        if (imgSrc) {
             img.src = imgSrc;
        }
        img.alt = prod.name || 'Product';
        // Graceful degradation for missing files on disk with offline inline SVG
        img.onerror = function() {
             this.onerror = null; // prevent infinite loops
             this.src = 'data:image/svg+xml;charset=UTF-8,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20width%3D%22300%22%20height%3D%22400%22%3E%3Crect%20width%3D%22100%25%22%20height%3D%22100%25%22%20fill%3D%22%23cccccc%22%2F%3E%3Ctext%20x%3D%2250%25%22%20y%3D%2250%25%22%20font-family%3D%22sans-serif%22%20font-size%3D%2220%22%20text-anchor%3D%22middle%22%20alignment-baseline%3D%22middle%22%20fill%3D%22%23666666%22%3ENo%20Image%3C%2Ftext%3E%3C%2Fsvg%3E';
        };
        
        const title = document.createElement('h3');
        title.textContent = prod.name || 'Product';
        
        const price = document.createElement('p');
        price.textContent = `${prod.price || '0.00'} LEI`;
        
        card.appendChild(img);
        card.appendChild(title);
        card.appendChild(price);
        
        // Attach Modal Click Payload
        card.addEventListener('click', () => {
            openProductModal(prod, imgSrc);
        });
        
        grid.appendChild(card);
    });
    
    container.appendChild(grid);
}

function setupSearch() {
    const searchForm = document.querySelector('.search-form');
    if (searchForm) {
        searchForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const input = searchForm.querySelector('input[name="search"]');
            if (input && input.value.trim() !== '') {
                fetchSearchResults(input.value.trim());
            }
        });
    }

    const imageUploadInput = document.getElementById('image-upload');
    if (imageUploadInput) {
        imageUploadInput.addEventListener('change', (e) => {
            if (e.target.files && e.target.files[0]) {
                const f = e.target.files[0];
                alert('Aparat Foto declanșat! Am capturat poza: ' + f.name + '\nTe rog așteaptă câteva secunde ca AI-ul să o proceseze!');
                uploadAndSearchImage(f);
                e.target.value = ''; // Permite reîncărcarea aceleiași imagini consecutiv
            }
        });
    }
}

function uploadAndSearchImage(file) {
    // Do not append specific category/subcategory so the ML searches the entire catalog globally
    const formData = new FormData();
    formData.append('image', file);

    // Display a temporary loading state
    const container = document.getElementById('products-container');
    if (container) {
        container.innerHTML = '<h2>Analyzing image & finding similar products...</h2>';
    }

    fetch('http://localhost/user/backend/upload_and_search.php', {
        method: 'POST',
        body: formData
    })
    .then(res => res.json())
    .then(data => {
        console.log("Visual Search Results:", data);
        if (data.error) {
            console.error(data.error);
            if (container) container.innerHTML = `<h2>Error: ${data.error}</h2>`;
            return;
        }
        renderProducts(data.products || [], 'Visual Search Results', `Similar to your uploaded image`);
    })
    .catch(err => {
        console.error("Upload error:", err);
        if (container) container.innerHTML = '<h2>Failed to process image. Make sure python & dependencies are intact.</h2>';
    });
}

function fetchSearchResults(query) {
    fetch(`http://localhost/user/backend/search.php?q=${encodeURIComponent(query)}`)
        .then(res => res.json())
        .then(data => {
            console.log("Fetched Search Results:", data);
            renderProducts(data.products, 'Search Results', `"${query}"`);
        })
        .catch(err => console.error(err));
}

// ---------------------------------------------------------
// CART & MODAL LOGIC
// ---------------------------------------------------------

function setupModalHandlers() {
    const modal = document.getElementById('productModal');
    const closeBtn = document.querySelector('.close-btn');
    const addToCartBtn = document.getElementById('modalAddToCart');

    if (closeBtn) {
        closeBtn.addEventListener('click', () => {
            modal.style.display = 'none';
        });
    }

    // Close when clicking outside of the modal content array
    window.addEventListener('click', (event) => {
        if (event.target === modal) {
            modal.style.display = 'none';
        }
    });

    if (addToCartBtn) {
        addToCartBtn.addEventListener('click', () => {
            const id = document.getElementById('modalProductId').value;
            const name = document.getElementById('modalTitle').textContent;
            const priceText = document.getElementById('modalPrice').textContent;
            const image = document.getElementById('modalImage').src;
            
            // Extract float from "132.93 LEI"
            const price = parseFloat(priceText.replace(/[^\d.-]/g, ''));

            addToCart({ id, name, price, image });
            
            // Log buy interaction
            logInteraction(id, 'buy');
            
            // Visual feedback
            const originalText = addToCartBtn.innerHTML;
            addToCartBtn.innerHTML = '<i class="fas fa-check"></i> Added!';
            addToCartBtn.style.backgroundColor = '#5cb85c';
            setTimeout(() => {
                addToCartBtn.innerHTML = originalText;
                addToCartBtn.style.backgroundColor = '';
                modal.style.display = 'none';
            }, 1000);
        });
    }
}

// Deschide modalul cu detalii produs si inregistreaza click-ul
function openProductModal(product, imgSrc) {
    const modal = document.getElementById('productModal');
    
    document.getElementById('modalImage').src = imgSrc;
    document.getElementById('modalTitle').textContent = product.name || 'Product';
    document.getElementById('modalDescription').textContent = product.description || 'No description available for this item.';
    document.getElementById('modalPrice').textContent = `${product.price || '0.00'} LEI`;
    
    // Hidden inputs payload
    const productId = product.product_id || product.id || encodeURIComponent(product.name);
    document.getElementById('modalProductId').value = productId;
    
    // Log click interaction
    logInteraction(productId, 'click');
    
    modal.style.display = 'block';
}

function addToCart(itemPayload) {
    fetch('http://localhost/user/backend/cart_handler.php?action=add', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(itemPayload)
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            updateCartBadge(data.cartCount);
        } else {
            console.error("Cart error:", data.message);
        }
    })
    .catch(err => console.error("Error adding to cart:", err));
}

function updateCartBadge(count = null) {
    const badge = document.getElementById('cart-badge');
    if (!badge) return;

    if (count !== null) {
        if (count > 0) {
            badge.textContent = count;
            badge.style.display = 'inline-block';
        } else {
            badge.style.display = 'none';
        }
    } else {
        // Fetch current count from server
        fetch('http://localhost/user/backend/cart_handler.php?action=get')
            .then(res => res.json())
            .then(data => {
                if (data.success && data.totalItems > 0) {
                    badge.textContent = data.totalItems;
                    badge.style.display = 'inline-block';
                } else {
                    badge.style.display = 'none';
                }
            })
            .catch(err => console.error("Error fetching cart:", err));
    }
}

// ---------------------------------------------------------
// INTERACTION TRACKING (fires async to backend)
// ---------------------------------------------------------

// Trimite click sau buy la backend; daca userul nu e logat nu facem nimic
function logInteraction(productId, action) {
    if (typeof LOGGED_IN_USER_ID === 'undefined' || LOGGED_IN_USER_ID === null) return;
    
    fetch('http://localhost/user/backend/log_interaction.php', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            user_id: LOGGED_IN_USER_ID,
            product_id: String(productId),
            action: action
        })
    })
    .then(res => res.json())
    .then(data => {
        console.log(`Interaction logged [${action}]:`, data);
    })
    .catch(err => console.error('Interaction log error:', err));
}