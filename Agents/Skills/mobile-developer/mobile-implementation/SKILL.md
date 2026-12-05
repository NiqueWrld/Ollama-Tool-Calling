---
name: mobile-implementation
description: Building or changing mobile app code.
---
1. Follow the platform's conventions (navigation, back behaviour, safe areas).
2. Handle offline, slow network, and permission-denied cases gracefully.
3. Keep work off the UI thread; avoid large re-renders and oversized images.
4. Store secrets and tokens in secure storage, never in plain preferences or source.
5. Support different screen sizes, dark mode, and accessibility labels.
6. Test on at least one small and one large screen size (emulator is fine).
