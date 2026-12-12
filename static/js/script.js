let cartItems = [];

let buttons = document.querySelectorAll(".order-btn");

buttons.forEach(function(button) {

    button.addEventListener("click", function() {

        let name = button.dataset.name;
        
        let price = Number(button.dataset.price);

        // Check food already exists
        let existingItem = cartItems.find(function(item) {
            return item.name === name;
        });

        // Increase quantity or add new food
        if (existingItem) {
            existingItem.quantity++;
        } else {
            cartItems.push({
                name: name,
                price: price,
                quantity: 1
            });
        }

        showCart();

    });

});


// Display Cart
function showCart() {

    let cartList = document.getElementById("cart-items");
    let cartCount = 0;
    let total = 0;

    cartList.innerHTML = "";

    cartItems.forEach(function(item) {

        cartCount = cartCount + item.quantity;
        total = total + (item.price * item.quantity);

        let div = document.createElement("div");
        div.className = "cart-item";
        let p = document.createElement("p");

        p.innerText = item.name + " × " + item.quantity + " = ₹" + (item.price * item.quantity);

        // Quantity Minus Button
let minusBtn = document.createElement("button");
minusBtn.innerText = "−";
minusBtn.className = "qty-btn";

minusBtn.onclick = function() {
    item.quantity--;

    if (item.quantity <= 0) {
        cartItems = cartItems.filter(function(cartItem) {
            return cartItem.name !== item.name;
        });
    }

    showCart();
};

// Quantity Plus Button
let plusBtn = document.createElement("button");
plusBtn.innerText = "+";
plusBtn.className = "qty-btn";

plusBtn.onclick = function() {
    item.quantity++;
    showCart();
};

// Remove Button
let removeBtn = document.createElement("button");
removeBtn.innerText = "Remove";
removeBtn.className = "remove-btn";

removeBtn.onclick = function() {
    cartItems = cartItems.filter(function(cartItem) {
        return cartItem.name !== item.name;
    });

    showCart();
};

// Add Buttons to Cart
div.appendChild(p);
div.appendChild(minusBtn);
div.appendChild(plusBtn);
div.appendChild(removeBtn);

cartList.appendChild(div);
    });
    // Update Count and Total
    document.getElementById("cart-count").innerText = cartCount;
    document.getElementById("cart-total").innerText = total;

    // Empty Cart Message
    if (cartItems.length === 0) {
        cartList.innerHTML = "<p>Your cart is empty.</p>";
    }

}


function placeOrder() {

    if (cartItems.length === 0) {
        alert("Your cart is empty!");
        return;
    }

    let orderDetails = [];

    cartItems.forEach(function(item) {
        orderDetails.push(item.name + " x " + item.quantity);
    });

    let totalAmount = document.getElementById("cart-total").innerText;

    document.getElementById("food-items").value = orderDetails.join(", ");
    document.getElementById("total-amount").value = totalAmount;

    document.getElementById("order-form").submit();
}


// Search + Category Filter

let searchInput = document.getElementById("search-food");

let categoryButtons = document.querySelectorAll(".category-btn");

let selectedCategory = "all";

function filterFoods() {

    let searchValue = searchInput.value.toLowerCase();

    let foodCards = document.querySelectorAll(".food-card");

    foodCards.forEach(function(card) {

        let foodName = card.querySelector("h3").innerText.toLowerCase();

        let foodCategory = card.dataset.category.toLowerCase();

        let matchSearch = foodName.includes(searchValue);

        let matchCategory = selectedCategory === "all" ||
                            foodCategory === selectedCategory;

        if (matchSearch && matchCategory) {

            card.style.display = "block";

        } else {

            card.style.display = "none";

        }

    });

}

searchInput.addEventListener("keyup", filterFoods);

categoryButtons.forEach(function(button) {

    button.addEventListener("click", function() {

        selectedCategory = button.dataset.category;

        categoryButtons.forEach(function(btn) {
            btn.classList.remove("active");
        });

        button.classList.add("active");

        filterFoods();

    });

});