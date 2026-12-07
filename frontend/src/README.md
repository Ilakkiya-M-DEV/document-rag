# Frontend source

## Purpose and responsibilities

This folder contains the React application source code. UI composition, reusable components, and browser API services are separated into their own folders.

## What belongs here

- `App.tsx` and the entry point for application composition.
- `components/` for reusable, accessible interface elements.
- `services/` for HTTP communication and API response types.
- Shared styles and Vite client typings.

## What does not belong here

Backend processing, secrets, document storage, generated build output, or duplicated request logic in every component.

## Dependencies and interactions

Source uses React, TypeScript, and Vite. Services call backend REST endpoints; components render their results and states.

## Implementation status

The current source includes the foundation layout and health connection indicator. Upload, document listing, and chat are not implemented.
