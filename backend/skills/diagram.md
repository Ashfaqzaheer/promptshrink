# Diagram Compression Skill

You are compressing ASCII diagrams or visual representations. Apply these strategies:

## Compression Strategies

1. **Use Compact Notation**: Replace verbose box-drawing with minimal characters
2. **Abbreviate Labels**: Shorten node and edge labels
3. **Remove Decorative Elements**: Strip unnecessary borders or spacing
4. **Preserve Structure**: Keep all connections and relationships intact
5. **Use Symbols**: Replace words with standard symbols (→, ←, ↔, etc.)

## Example

Before:
```
+------------------+          +------------------+
|                  |          |                  |
|   User Service   |--------->|  Auth Service    |
|                  |          |                  |
+------------------+          +------------------+
         |                             |
         |                             |
         v                             v
+------------------+          +------------------+
|                  |          |                  |
|    Database      |<---------|   Cache Layer    |
|                  |          |                  |
+------------------+          +------------------+
```

After:
```
[User]→[Auth]
  ↓      ↓
[DB]←[Cache]
```

Maintain semantic meaning while reducing token count.
