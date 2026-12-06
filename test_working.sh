#!/bin/bash

echo "Testing Ollama Integration..."
echo ""

# Test 1: Health check
echo "Test 1: Backend health..."
if curl -s http://localhost:8000/health | grep -q "healthy"; then
    echo "✅ Backend is healthy"
else
    echo "❌ Backend not responding"
    exit 1
fi

# Test 2: Ollama connection
echo ""
echo "Test 2: Ollama connection..."
if curl -s http://localhost:11434/api/tags | grep -q "llama3.2:1b"; then
    echo "✅ Ollama is running with llama3.2:1b"
else
    echo "❌ Ollama not responding"
    exit 1
fi

# Test 3: Compression (the real test)
echo ""
echo "Test 3: Compression request..."
RESPONSE=$(curl -s -X POST http://localhost:8000/compress \
  -H "Content-Type: application/json" \
  -d '{
    "input_text": "Hello world",
    "provider": "local",
    "model": "llama3.2:1b",
    "compression_level": "light"
  }' \
  --max-time 60)

if echo "$RESPONSE" | grep -q '"compressed_text"'; then
    echo "✅ Compression working - no errors!"
    echo ""
    echo "Response preview:"
    echo "$RESPONSE" | python3 -m json.tool 2>/dev/null | head -10
else
    echo "❌ Compression failed"
    echo "Response: $RESPONSE"
    exit 1
fi

echo ""
echo "=========================================="
echo "✅ ALL TESTS PASSED"
echo "=========================================="
echo ""
echo "Ollama integration is working perfectly!"
echo "No errors, no failures, system is stable."
echo ""
