<?php
// user/frontend/index.php
session_start();
?>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
   <script 
    src="https://kit.fontawesome.com/9b92096c7e.js" crossorigin="anonymous">
   </script>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swiper@12/swiper-bundle.min.css"/>

    <script src="https://cdn.jsdelivr.net/npm/swiper@12/swiper-bundle.min.js"></script>
   
    <link rel="stylesheet" href="style.css">
    <title>Document</title>
   
</head>
<body>
   
<header>
    <div class="heading">
        <div class="left-heading">
            <div class="logo">
                <a href="/user/frontend/index.php">
                    <img src="/images/pngtree-store-icon-in-line-style-png-image_1736161.jpg"/>
                </a>
            </div>
            <div class="search-bar" style="display: flex; align-items: center; justify-content: flex-start; min-width: 400px;">
                <form class="search-form" style="margin-right: 15px; display: flex; align-items: center;">
                    <input type="search" name="search" placeholder="search..." style="flex-grow: 1;">
                    <input type="submit" name="submit" value="submit">
                </form>
                
                <!-- Visual Image Search Additions -->
                <label for="image-upload" title="Search by image" class="camera-icon-wrapper">
                    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#333" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="camera-icon-svg">
                        <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"></path>
                        <circle cx="12" cy="13" r="4"></circle>
                    </svg>
                </label>
                <input type="file" id="image-upload" accept="image/*" style="display: none;">
            </div>
        </div>
        <div class="right-heading">
            <div class="login-status">
                <?php if (!isset($_SESSION['user_id'])): ?>
                    <a href="login.php" style="color: inherit; text-decoration: none;">
                        <div class="login"><i class="fa-solid fa-right-to-bracket fa-2x"></i></div>
                    </a>
                    <a href="register.php" style="color: inherit; text-decoration: none;">
                        <div class="register"><i class="fas fa-user-times fa-2x"></i></div>
                    </a>
                <?php else: ?>
                    <a href="../backend/logout.php" style="color: inherit; text-decoration: none;">
                        <div class="logout"><i class="fas fa-sign-out-alt fa-2x"></i></div>
                    </a>
                    <div class="logged-user">
                        <i class="fas fa-user-check fa-2x"></i> 
                        <span class="username"><?php echo htmlspecialchars($_SESSION['username']); ?></span>
                    </div>
                <?php endif; ?>
            </div>
            <div class="cart" style="position: relative;">
                <a href="view_cart.php" style="color: inherit; text-decoration: none;">
                    <i class="fas fa-shopping-cart fa-2x"></i>
                    <span id="cart-badge" style="position: absolute; top: -10px; right: -10px; background-color: #d9534f; color: white; border-radius: 50%; padding: 2px 6px; font-size: 12px; font-weight: bold; display: none;">0</span>
                </a>
            </div>
        </div>
    </div>
    <div class="navigation"></div>
</header>
<main>
</main>
<footer>
    <div class="general-info">
         <div class="help">
        <h3>Help</h3>
        <ul>
            <li>Frequent questions</li>
            <li>Delivery info</li>
            <li>Arrange a return</li>
            <li>Product recall</li>
            <li>Customer support</li>

        </ul>
    </div>
    <div class="store-location">
        <h3>Where you can find us</h3>
        <ul>
            <li>Bucharest</li>
            <li>Cluj</li>
            <li>Brasov</li>
            <li>Oradea</li>
            <li>Bacau</li>
        </ul>
    </div>
    <div class="legal">
        <h3>Privacy & legal</h3>
        <ul>
            <li>Cookies and privacy policy</li>
            <li>Terms & conditions</li>
        </ul>
    </div>
    </div>
   
</footer>

<!-- Product Detail Modal -->
<div id="productModal" class="modal hidden">
    <div class="modal-content">
        <span class="close-btn">&times;</span>
        <div class="modal-body">
            <div class="modal-image-container">
                <img id="modalImage" src="" alt="Product Image">
            </div>
            <div class="modal-details">
                <h2 id="modalTitle">Product Title</h2>
                <p id="modalDescription" class="modal-desc">Description goes here.</p>
                <div class="price-container">
                    <span id="modalPrice">0,00 LEI</span>
                </div>
                <!-- Hidden inputs to store complete data for the handler -->
                <input type="hidden" id="modalProductId">
                <button id="modalAddToCart" class="btn add-to-cart-btn">
                    <i class="fas fa-cart-plus"></i> Add to Cart
                </button>
            </div>
        </div>
    </div>
</div>

<script>
    // Trimitem user_id-ul din sesiunea PHP catre JavaScript
    // Daca nu e logat, e null si JS-ul va afisa produse generice in loc de recomandari
    const LOGGED_IN_USER_ID = <?php echo isset($_SESSION['user_id']) ? intval($_SESSION['user_id']) : 'null'; ?>;
</script>
<script src="global.js?v=7"></script>
</body>
</html>