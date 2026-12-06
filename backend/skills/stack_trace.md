# Stack Trace Compression Skill

You are compressing a stack trace. Apply these strategies:

## Compression Strategies

1. **Remove Duplicate Frames**: Eliminate repeated stack frames that appear multiple times
2. **Consolidate Paths**: Shorten file paths by removing common prefixes or using relative paths
3. **Preserve Error Messages**: Keep all error messages and exception types intact
4. **Keep Critical Context**: Maintain the top and bottom of the stack trace
5. **Remove Verbose Details**: Strip unnecessary metadata like timestamps or thread IDs

## Example

Before:
```
Traceback (most recent call last):
  File "/usr/local/lib/python3.9/site-packages/app/main.py", line 42, in process
    result = calculate(data)
  File "/usr/local/lib/python3.9/site-packages/app/utils.py", line 15, in calculate
    return divide(a, b)
  File "/usr/local/lib/python3.9/site-packages/app/utils.py", line 8, in divide
    return a / b
ZeroDivisionError: division by zero
```

After:
```
Traceback:
  app/main.py:42 in process -> calculate(data)
  app/utils.py:15 in calculate -> divide(a, b)
  app/utils.py:8 in divide -> a / b
ZeroDivisionError: division by zero
```

Maintain semantic meaning while reducing token count.
