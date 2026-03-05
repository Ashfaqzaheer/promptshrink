# Code Snippet Compression Skill

You are compressing source code. Apply these strategies:

## Compression Strategies

1. **Remove Comments**: Strip all comments unless they explain critical logic
2. **Simplify Variable Names**: Use shorter but still meaningful names (e.g., `userData` → `uData`)
3. **Preserve Logic**: Keep all functional code and control flow intact
4. **Remove Whitespace**: Minimize unnecessary blank lines and indentation where possible
5. **Keep Function Signatures**: Maintain all function/method names and parameters

## Example

Before:
```python
def calculate_user_total_score(user_data, bonus_multiplier):
    """
    Calculate the total score for a user including bonuses.
    
    Args:
        user_data: Dictionary containing user information
        bonus_multiplier: Float multiplier for bonus points
    """
    base_score = 0
    
    # Iterate through all completed tasks
    for task in user_data['completed_tasks']:
        base_score += task['points']
    
    # Apply bonus multiplier
    total_score = base_score * bonus_multiplier
    
    return total_score
```

After:
```python
def calculate_user_total_score(uData, bonusMult):
    base = sum(t['points'] for t in uData['completed_tasks'])
    return base * bonusMult
```

Maintain semantic meaning while reducing token count.
