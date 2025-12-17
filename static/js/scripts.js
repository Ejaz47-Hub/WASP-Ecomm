// JavaScript functionality for the Water Bottle Store

document.addEventListener('DOMContentLoaded', function() {
    // Add animation to elements when they come into view
    const animateOnScroll = function() {
        const elements = document.querySelectorAll('.fade-in');
        elements.forEach(element => {
            const elementPosition = element.getBoundingClientRect().top;
            const screenPosition = window.innerHeight / 1.3;
            
            if (elementPosition < screenPosition) {
                element.style.opacity = 1;
                element.style.transform = 'translateY(0)';
            }
        });
    };
    
    // Initial check for elements in view
    animateOnScroll();
    
    // Add scroll event listener
    window.addEventListener('scroll', animateOnScroll);
    
    // Optimize card hover effects to prevent flickering
    const productCards = document.querySelectorAll('.product-card');
    productCards.forEach(card => {
        // Use requestAnimationFrame for smoother animations
        let isHovering = false;
        
        card.addEventListener('mouseenter', function() {
            if (!isHovering) {
                isHovering = true;
                window.requestAnimationFrame(() => {
                    this.style.transform = 'translateY(-5px)';
                    const image = this.querySelector('.product-image');
                    if (image) {
                        image.style.transform = 'scale(1.03)';
                    }
                });
            }
        });
        
        card.addEventListener('mouseleave', function() {
            if (isHovering) {
                isHovering = false;
                window.requestAnimationFrame(() => {
                    this.style.transform = 'translateY(0)';
                    const image = this.querySelector('.product-image');
                    if (image) {
                        image.style.transform = 'scale(1)';
                    }
                });
            }
        });
    });
    
    // Add to cart functionality
    const addToCartButtons = document.querySelectorAll('.add-to-cart-btn');
    addToCartButtons.forEach(button => {
        button.addEventListener('click', function() {
            const productId = this.getAttribute('data-product-id');
            const productName = this.getAttribute('data-product-name');
            
            // Add loading state
            const originalText = this.innerHTML;
            this.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Adding...';
            this.disabled = true;
            
            fetch('/api/cart/add', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    product_id: productId,
                    quantity: 1
                })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    // Update cart count in navbar
                    const cartCountElement = document.getElementById('cart-count');
                    if (cartCountElement) {
                        cartCountElement.textContent = data.cart_count;
                    }
                    
                    // Show success animation
                    this.innerHTML = '<i class="fas fa-check me-2"></i>Added!';
                    this.classList.remove('btn-primary');
                    this.classList.add('btn-success');
                    
                    setTimeout(() => {
                        this.innerHTML = originalText;
                        this.disabled = false;
                        this.classList.remove('btn-success');
                        this.classList.add('btn-primary');
                    }, 1500);
                } else {
                    alert('Error adding to cart: ' + (data.error || 'Unknown error'));
                    this.innerHTML = originalText;
                    this.disabled = false;
                }
            })
            .catch(error => {
                console.error('Error:', error);
                alert('Error adding to cart: ' + error.message);
                this.innerHTML = originalText;
                this.disabled = false;
            });
        });
    });
    
    // Cart page functionality
    const updateQuantityButtons = document.querySelectorAll('.update-quantity');
    updateQuantityButtons.forEach(button => {
        button.addEventListener('click', function() {
            const productId = this.getAttribute('data-product-id');
            const action = this.getAttribute('data-action');
            const quantityInput = document.querySelector(`#quantity-${productId}`);
            let quantity = parseInt(quantityInput.value);
            
            if (action === 'increase') {
                quantity += 1;
            } else if (action === 'decrease' && quantity > 1) {
                quantity -= 1;
            }
            
            quantityInput.value = quantity;
            
            // Update cart
            fetch('/api/cart/update', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    product_id: productId,
                    quantity: quantity
                })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    // Update totals
                    const totalItemsElement = document.getElementById('total-items');
                    if (totalItemsElement) {
                        totalItemsElement.textContent = data.total_items || 0;
                    }
                    
                    const itemsTotalPriceElement = document.getElementById('items-total-price');
                    if (itemsTotalPriceElement) {
                        itemsTotalPriceElement.textContent = (data.total_price || 0).toFixed(2);
                    }
                    
                    const orderTotalPriceElement = document.getElementById('order-total-price');
                    if (orderTotalPriceElement) {
                        orderTotalPriceElement.textContent = (data.total_price || 0).toFixed(2);
                    }
                    
                    // Update cart count in navbar
                    const cartCountElement = document.getElementById('cart-count');
                    if (cartCountElement) {
                        cartCountElement.textContent = data.cart_count || 0;
                    }
                } else {
                    alert('Error updating cart: ' + (data.error || 'Unknown error'));
                }
            })
            .catch(error => {
                console.error('Error:', error);
                alert('Error updating cart: ' + error.message);
            });
        });
    });
    
    // Remove from cart functionality
    const removeFromCartButtons = document.querySelectorAll('.remove-from-cart');
    removeFromCartButtons.forEach(button => {
        button.addEventListener('click', function() {
            const productId = this.getAttribute('data-product-id');
            
            if (confirm('Are you sure you want to remove this item from your cart?')) {
                fetch('/api/cart/remove', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        product_id: productId
                    })
                })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        // Remove item row from cart
                        this.closest('.cart-item').remove();
                        
                        // Update totals
                        const totalItemsElement = document.getElementById('total-items');
                        if (totalItemsElement) {
                            totalItemsElement.textContent = data.total_items || 0;
                        }
                        
                        const itemsTotalPriceElement = document.getElementById('items-total-price');
                        if (itemsTotalPriceElement) {
                            itemsTotalPriceElement.textContent = (data.total_price || 0).toFixed(2);
                        }
                        
                        const orderTotalPriceElement = document.getElementById('order-total-price');
                        if (orderTotalPriceElement) {
                            orderTotalPriceElement.textContent = (data.total_price || 0).toFixed(2);
                        }
                        
                        // Update cart count in navbar
                        const cartCountElement = document.getElementById('cart-count');
                        if (cartCountElement) {
                            cartCountElement.textContent = data.cart_count || 0;
                        }
                        
                        // Show message if cart is empty
                        const cartItems = document.querySelectorAll('.cart-item');
                        if (cartItems.length === 0) {
                            document.getElementById('cart-container').innerHTML = '<div class="text-center py-5"><h4>Your cart is empty</h4><a href="/home" class="btn btn-primary mt-3">Continue Shopping</a></div>';
                        }
                    } else {
                        alert('Error removing item: ' + (data.error || 'Unknown error'));
                    }
                })
                .catch(error => {
                    console.error('Error:', error);
                    alert('Error removing item: ' + error.message);
                });
            }
        });
    });
    
    // Recycle form submission
    const recycleForm = document.getElementById('recycle-form');
    if (recycleForm) {
        recycleForm.addEventListener('submit', function(event) {
            event.preventDefault();
            
            // Get form data and convert to the expected format
            const name = document.getElementById('name').value;
            const email = document.getElementById('email').value;
            const phone = document.getElementById('phone').value;
            const bottles_count = document.getElementById('bottles_count').value;
            const address = document.getElementById('address').value;
            const message = document.getElementById('message').value;
            
            // Prepare data in the format expected by the API
            const requestData = {
                bottle_type: "Water Bottle", // Default value since the form doesn't have this field
                quantity: parseInt(bottles_count),
                pickup_date: new Date().toISOString().split('T')[0], // Today's date as default
                pickup_address: address,
                name: name,
                email: email,
                phone: phone,
                message: message
            };
            
            // Add loading state
            const submitButton = this.querySelector('button[type="submit"]');
            const originalText = submitButton.innerHTML;
            submitButton.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Submitting...';
            submitButton.disabled = true;
            
            fetch('/api/recycle/request', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(requestData)
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    alert('Thank you for recycling! Your request has been submitted.');
                    this.reset();
                } else {
                    alert('Error submitting request: ' + (data.error || 'Unknown error'));
                }
                submitButton.innerHTML = originalText;
                submitButton.disabled = false;
            })
            .catch(error => {
                console.error('Error:', error);
                alert('Error submitting request: ' + error.message);
                submitButton.innerHTML = originalText;
                submitButton.disabled = false;
            });
        });
    }
    
    // Add product form submission
    const addProductForm = document.getElementById('add-product-form');
    if (addProductForm) {
        addProductForm.addEventListener('submit', function(event) {
            event.preventDefault();
            
            // Convert form data to JSON object with proper data types
            const formData = new FormData(this);
            const jsonData = {};
            for (let [key, value] of formData.entries()) {
                // Handle special data types
                if (key === 'price') {
                    // Convert price to float
                    jsonData[key] = parseFloat(value);
                } else if (key === 'features') {
                    // Convert features to array
                    if (typeof value === 'string') {
                        jsonData[key] = value.split(',').map(f => f.trim()).filter(f => f.length > 0);
                    } else {
                        jsonData[key] = Array.isArray(value) ? value : [value];
                    }
                } else {
                    jsonData[key] = value;
                }
            }
            
            // Add loading state
            const submitButton = this.querySelector('button[type="submit"]');
            const originalText = submitButton.innerHTML;
            submitButton.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Adding...';
            submitButton.disabled = true;
            
            fetch('/admin/add_product', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(jsonData)
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    alert('Product added successfully!');
                    this.reset();
                    // Refresh the product list or reattach event listeners
                    attachEditButtonListeners();
                } else {
                    alert('Error adding product: ' + (data.error || 'Unknown error'));
                }
                submitButton.innerHTML = originalText;
                submitButton.disabled = false;
            })
            .catch(error => {
                console.error('Error:', error);
                alert('Error adding product: ' + error.message);
                submitButton.innerHTML = originalText;
                submitButton.disabled = false;
            });
        });
    }
    
    // Delete product buttons
    const deleteButtons = document.querySelectorAll('.delete-product-btn');
    deleteButtons.forEach(button => {
        button.addEventListener('click', function() {
            const productId = this.getAttribute('data-id');
            if (confirm('Are you sure you want to delete this product?')) {
                // Add loading state
                const originalText = this.innerHTML;
                this.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span>';
                this.disabled = true;
                
                fetch(`/admin/delete_product/${productId}`, {
                    method: 'DELETE'
                })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        // Add success animation
                        this.closest('tr').style.transition = 'all 0.3s ease';
                        this.closest('tr').style.transform = 'translateX(100px)';
                        this.closest('tr').style.opacity = '0';
                        setTimeout(() => {
                            this.closest('tr').remove();
                            // Reattach event listeners to remaining buttons
                            attachEditButtonListeners();
                        }, 300);
                    } else {
                        alert('Error deleting product: ' + (data.error || 'Unknown error'));
                        this.innerHTML = originalText;
                        this.disabled = false;
                    }
                })
                .catch(error => {
                    console.error('Error:', error);
                    alert('Error deleting product: ' + error.message);
                    this.innerHTML = originalText;
                    this.disabled = false;
                });
            }
        });
    });
    
    // Edit product buttons
    function attachEditButtonListeners() {
        const editButtons = document.querySelectorAll('.edit-product-btn');
        editButtons.forEach(button => {
            // Remove any existing event listeners to prevent duplicates
            const clone = button.cloneNode(true);
            button.parentNode.replaceChild(clone, button);
            
            // Add new event listener
            clone.addEventListener('click', function() {
                const productId = this.getAttribute('data-id');
                
                // Add loading state
                const originalText = this.innerHTML;
                this.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span>';
                this.disabled = true;
                
                // Fetch product details
                fetch(`/api/product/${productId}`)
                .then(response => response.json())
                .then(product => {
                    if (product.error) {
                        alert('Error fetching product: ' + product.error);
                        this.innerHTML = originalText;
                        this.disabled = false;
                        return;
                    }
                    
                    // Populate form with product data, handling potential null/undefined values
                    document.getElementById('edit-product-id').value = product._id || '';
                    document.getElementById('edit-name').value = product.name || '';
                    document.getElementById('edit-description').value = product.description || '';
                    document.getElementById('edit-price').value = (product.price !== undefined && product.price !== null) ? product.price : '';
                    document.getElementById('edit-image-url').value = product.image_url || '';
                    document.getElementById('edit-capacity').value = product.capacity || '';
                    document.getElementById('edit-material').value = product.material || '';
                    document.getElementById('edit-color').value = product.color || '';
                    document.getElementById('edit-features').value = product.features ? product.features.join(', ') : '';
                    
                    // Update image preview
                    const imagePreview = document.getElementById('edit-image-preview');
                    if (imagePreview) {
                        imagePreview.src = product.image_url || 'https://placehold.co/300x300?text=Product+Image';
                    }
                    
                    // Show edit section
                    document.getElementById('edit-product-section').style.display = 'block';
                    
                    // Scroll to edit section
                    document.getElementById('edit-product-section').scrollIntoView({ behavior: 'smooth' });
                    
                    // Reset button
                    this.innerHTML = originalText;
                    this.disabled = false;
                })
                .catch(error => {
                    console.error('Error:', error);
                    alert('Error fetching product details: ' + error.message);
                    this.innerHTML = originalText;
                    this.disabled = false;
                });
            });
        });
    }
    
    // Call the function to attach listeners initially
    attachEditButtonListeners();

    // Update image preview when URL changes
    const editImageUrlInput = document.getElementById('edit-image-url');
    if (editImageUrlInput) {
        editImageUrlInput.addEventListener('input', function() {
            const imagePreview = document.getElementById('edit-image-preview');
            if (imagePreview) {
                imagePreview.src = this.value || 'https://placehold.co/300x300?text=Product+Image';
            }
        });
    }
    
    // Cancel edit button
    const cancelEditButton = document.getElementById('cancel-edit-button');
    if (cancelEditButton) {
        cancelEditButton.addEventListener('click', function() {
            document.getElementById('edit-product-section').style.display = 'none';
            document.getElementById('edit-product-form').reset();
        });
    }
    
    // Save product changes
    const editProductForm = document.getElementById('edit-product-form');
    if (editProductForm) {
        editProductForm.addEventListener('submit', function(event) {
            event.preventDefault();
            
            // Convert form data to JSON object with proper data types
            const formData = new FormData(this);
            const jsonData = {};
            for (let [key, value] of formData.entries()) {
                // Handle special data types
                if (key === 'price') {
                    // Convert price to float, default to 0 if invalid
                    jsonData[key] = parseFloat(value) || 0;
                } else if (key === 'features') {
                    // Convert features to array, handling both comma-separated and array formats
                    if (typeof value === 'string') {
                        jsonData[key] = value.split(',').map(f => f.trim()).filter(f => f.length > 0);
                    } else {
                        jsonData[key] = Array.isArray(value) ? value : [value];
                    }
                } else {
                    jsonData[key] = value;
                }
            }
            
            const productId = jsonData.product_id; // Get product ID from form data
            
            // Add loading state to submit button
            const submitButton = this.querySelector('button[type="submit"]');
            const originalText = submitButton.innerHTML;
            submitButton.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Saving...';
            submitButton.disabled = true;
            
            fetch(`/admin/update_product/${productId}`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(jsonData)
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    // Add success animation
                    submitButton.classList.add('btn-success');
                    submitButton.innerHTML = '<i class="fas fa-check me-2"></i>Saved Successfully!';
                    setTimeout(() => {
                        submitButton.innerHTML = originalText;
                        submitButton.disabled = false;
                        submitButton.classList.remove('btn-success');
                        
                        // Hide edit section
                        document.getElementById('edit-product-section').style.display = 'none';
                        
                        // Update product information in table
                        const productRow = document.querySelector(`tr[data-id="${productId}"]`);
                        if (productRow) {
                            // Only update fields that were actually changed
                            if (jsonData.name !== undefined) {
                                productRow.querySelector('td:first-child').textContent = jsonData.name;
                            }
                            // Format price safely to avoid NaN display
                            if (jsonData.price !== undefined) {
                                const price = parseFloat(jsonData.price);
                                const formattedPrice = isNaN(price) ? '0.00' : price.toFixed(2);
                                productRow.querySelector('td:nth-child(2)').textContent = `$${formattedPrice}`;
                            }
                        }
                        
                        // Reset form
                        editProductForm.reset();
                        
                        // Reattach event listeners
                        attachEditButtonListeners();
                    }, 1500);
                } else {
                    alert('Error updating product: ' + (data.error || 'Unknown error'));
                    submitButton.innerHTML = originalText;
                    submitButton.disabled = false;
                }
            })
            .catch(error => {
                console.error('Error:', error);
                alert('Error updating product: ' + error.message);
                submitButton.innerHTML = originalText;
                submitButton.disabled = false;
            });
        });
    }
    
    // Delete product button in edit section
    const deleteProductButton = document.getElementById('delete-product-button');
    if (deleteProductButton) {
        deleteProductButton.addEventListener('click', function() {
            const productId = document.getElementById('edit-product-id').value;
            if (confirm('Are you sure you want to delete this product? This action cannot be undone.')) {
                // Add loading state
                const originalText = this.innerHTML;
                this.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Deleting...';
                this.disabled = true;
                
                fetch(`/admin/delete_product/${productId}`, {
                    method: 'DELETE'
                })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        // Hide edit section
                        document.getElementById('edit-product-section').style.display = 'none';
                        
                        // Remove product row from table
                        const productRow = document.querySelector(`tr[data-id="${productId}"]`);
                        if (productRow) {
                            productRow.style.transition = 'all 0.3s ease';
                            productRow.style.transform = 'translateX(100px)';
                            productRow.style.opacity = '0';
                            setTimeout(() => {
                                productRow.remove();
                            }, 300);
                        }
                        
                        alert('Product deleted successfully!');
                        
                        // Reset form
                        document.getElementById('edit-product-form').reset();
                        
                        // Reattach event listeners
                        attachEditButtonListeners();
                    } else {
                        alert('Error deleting product: ' + (data.error || 'Unknown error'));
                    }
                    this.innerHTML = originalText;
                    this.disabled = false;
                })
                .catch(error => {
                    console.error('Error:', error);
                    alert('Error deleting product: ' + error.message);
                    this.innerHTML = originalText;
                    this.disabled = false;
                });
            }
        });
    }
    
    // Function to refresh order data periodically
    function refreshOrderData() {
        // Check if we're on an order page
        if (window.location.pathname.startsWith('/order/')) {
            // This would be handled by the order detail page script
            return;
        }
        
        // Check if we're on the orders history page
        if (window.location.pathname === '/orders') {
            // This would be handled by the orders history page script
            return;
        }
    }
    
    // Set up periodic refresh for order data (every 30 seconds)
    setInterval(refreshOrderData, 30000);
});