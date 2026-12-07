# Frontend components

## Purpose and responsibilities

Contains reusable React UI components that present a distinct part of the interface and its user-visible state.

## What belongs here

Components with typed props, semantic markup, and focused display or interaction behavior. Keep API transport in `src/services/`.

## What does not belong here

Backend code, global application bootstrapping, large unrelated page compositions, or copied fetch implementations.

## Dependencies and interactions

Components use React and may call a typed service for data. The application composes them from `src/App.tsx`.

## Implementation status

`ConnectionStatus.tsx` calls the health service and displays checking, connected, and disconnected states. Other feature components will be added only as their phases are authorized.
