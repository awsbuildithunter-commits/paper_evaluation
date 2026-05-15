# Unit Test Cases

## Marks validation

1. clear max marks should pass
2. missing max marks should need review
3. low marks confidence should need review
4. medium marks confidence should pass with flag

## Awarded marks validation

1. awarded marks below max marks should pass
2. awarded marks equal to max marks should pass
3. awarded marks greater than max marks should fail
4. blank answer with full marks should fail
5. unreadable answer with full marks should fail

## Objective evaluator

1. true/false exact match
2. fill blank exact match
3. fill blank case-insensitive match
4. one-word answer with spelling tolerance
