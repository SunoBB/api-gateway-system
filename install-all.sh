#!/bin/bash
echo "📦 Installing dependencies for all services..."

for dir in gateway-standalone auth-service-independent user-service-independent product-service-independent order-service-independent; do
    echo "Installing $dir..."
    cd $dir
    pip install -r requirements.txt
    cd ..
done

echo "✅ All dependencies installed!"
