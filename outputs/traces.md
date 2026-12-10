# Agent traces

## My embedded web app inside Discord gets blocked by the browser's Content Security Policy whenever it tries to fetch data from my external backend API. Why is this happening and how do I fix it?

Thread: `csp`

**Tool calls:** `search_discord_docs({"query": "Content Security Policy embedded web app fetch external backend API"})`

**Final answer:**

The Content Security Policy (CSP) blocking your embedded web app from fetching data from your external backend API occurs because Discord sandboxed Activities restrict direct access to external URLs to prevent malicious activity and hide users' IP addresses.

To fix this, you should use the Embedded App SDK's `patchUrlMappings` API to configure allowed external resource requests. This allows your app to make secure, authorized requests to your backend API while complying with Discord's CSP.

### Steps to Fix:
1. **Define a URL Mapping**:
   - In the Discord Developer Portal, create a URL mapping (e.g., `/api` → `your-backend-api.com`).

2. **Use `patchUrlMappings` in Your Code**:
   - Initialize the SDK and call `patchUrlMappings` with your defined mappings.
   - Example:
     ```javascript
     import { patchUrlMappings } from '@discord/embedded-app-sdk';

     async function setupApp() {
       if (process.env.NODE_ENV === 'production') {
         patchUrlMappings([{ prefix: '/api', target: 'your-backend-api.com' }]);
       }
       // Proceed with app initialization
     }
     ```

3. **Ensure Proper Environment Checks**:
   - Only apply the mapping in production to avoid unintended exposure in development.

> ⚠️ Note: `patchUrlMappings` modifies browser-level network requests (e.g., `fetch`, `XMLHttpRequest`). Use it only when necessary and be aware of potential side effects in third-party libraries.

This approach ensures your app can securely communicate with your backend API while staying within Discord's sandboxed environment.

**Source**: [Using External Resources](https://docs.discord.com/developers/activities/development-guides/networking) and [patchUrlMappings API](https://docs.discord.com/developers/activities/development-guides/networking) in Discord Developer Docs.  
URL: https://docs.discord.com/developers/activities/development-guides/networking

---

## What is the Gateway Close Event code for Invalid Shard, and can you reconnect?

Thread: `shard`

**Tool calls:** `search_discord_docs({"query": "Gateway Close Event code Invalid Shard and reconnection"})`

**Final answer:**

The provided search results do not cover the Gateway Close Event code for "Invalid Shard" or whether reconnection is possible in such cases. Therefore, the Discord developer documentation does not contain the answer to this specific query.

Docs don't cover it.

---

## What's today's date?

Thread: `date`

**Tool calls:** `get_time({"timezone": "UTC"})`

**Final answer:**

Today's date is Thursday, 10 December 2026.

---

## What are Linked Roles in Discord?

Thread: `roles`

**Tool calls:** `search_discord_docs({"query": "Linked Roles in Discord"})`

**Final answer:**

Linked Roles in Discord are a feature that allows users to connect their accounts to third-party services and gain access to specific roles based on predefined criteria. These criteria can include having a verified account, meeting certain stats, or having a specific number of followers.

To implement Linked Roles, an app must:

1. Define role connection metadata that specifies the criteria for the role (e.g., verified account, follower count).
2. Set up an OAuth2 flow that requests the `role_connections.write` scope, enabling the app to update a user's role connection information.
3. Allow users to connect their accounts through the Discord OAuth2 consent screen, where they authorize the app to access their data.

Once a user connects their account and meets the criteria, they are granted the linked role. This role can then be assigned to users in a server, and it remains even after the invite expires or is deleted.

For more details, refer to the official tutorial: [Configuring App Metadata for Linked Roles](https://docs.discord.com/developers/tutorials/configuring-app-metadata-for-linked-roles). 

Source URL: https://docs.discord.com/developers/tutorials/configuring-app-metadata-for-linked-roles

---

## Give me the .env variables needed for that tutorial, with a comment header containing today's date.

Thread: `roles`

**Tool calls:** `search_discord_docs({"query": ".env variables for linked roles tutorial"})`, `get_time({"timezone": "UTC"})`

**Final answer:**

```
# .env variables for Linked Roles Tutorial - December 10, 2026
DISCORD_CLIENT_ID: <your-OAuth2-client-ID>
DISCORD_CLIENT_SECRET: <your-OAuth2-client-secret>
DISCORD_TOKEN: <your-bot-token>
DISCORD_REDIRECT_URI: https://<your-project-name>.glitch.me/discord-oauth-callback
COOKIE_SECRET: <randomly-generated-UUID>
```

Note: Replace the placeholder values with your actual credentials and a randomly generated UUID. Ensure your `.env` file is added to your `.gitignore` to prevent secrets from being committed to version control.

Source URL: https://docs.discord.com/developers/tutorials/configuring-app-metadata-for-linked-roles

---

## Hi, what can you help me with?

Thread: `hi`

**Tool calls:** none

**Final answer:**

Hi! I'm here to help. What would you like to know or work on? 😊

---

## Is Discord having any outages right now?

Thread: `status`

**Tool calls:** `get_discord_status({})`

**Final answer:**

Discord is currently operational with no outages or incidents. All systems are running normally.

---
