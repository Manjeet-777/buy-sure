# BuySure API Access & Integration Matrix

This document tracks the authorization, credential requirements, and current implementation status of every external provider in BuySure.

| Provider / Marketplace | Region | Authorized Mechanism | Required Credentials / Approval | Current Status (Milestone 1) |
| :--- | :--- | :--- | :--- | :--- |
| **Flipkart** | IN (`INR`) | Flipkart Affiliate Product API (`https://affiliate-api.flipkart.net/affiliate/1.0/product.json`) | `FLIPKART_AFFILIATE_ID`, `FLIPKART_AFFILIATE_TOKEN` | **Implemented (`live` when configured, `credentials_required` otherwise)** |
| **Amazon India** | IN (`INR`) | Amazon Creators API (OAuth 2.0 Client Credentials + `Offers V2`, replacing PA-API 5.0) | Associates Central approval + qualifying sales, `AMAZON_CREDENTIAL_ID`, `AMAZON_CREDENTIAL_SECRET`, `AMAZON_CREDENTIAL_VERSION`, `AMAZON_PARTNER_TAG` | **Prepared (`credentials_required` / pending Creators API OAuth setup)** |
| **Myntra** | IN (`INR`) | Official Partner / Affiliate API (pending commercial agreement) | Partner API credentials & written terms | **Skeleton (`pending_access`)** |
| **Meesho** | IN (`INR`) | Official Supplier / Partner API (pending access) | Partner API credentials & written terms | **Skeleton (`pending_access`)** |
| **Croma** | IN (`INR`) | Official Tata Digital / Croma Partner API (pending access) | Partner API credentials & written terms | **Skeleton (`pending_access`)** |
| **Reliance Digital** | IN (`INR`) | Official Reliance Retail Partner API (pending access) | Partner API credentials & written terms | **Skeleton (`pending_access`)** |
| **BuyHatke Pricing** | IN | Official Pricing Intelligence API (pending docs & written data-use permission) | Written license, API documentation, API credentials | **Disabled Stub (Milestone 2+)** |
| **YouTube Data API v3** | Global | Google Cloud YouTube Data API v3 (`search`, `videos`) + authorized/user-provided transcripts | `YOUTUBE_API_KEY` | **Not implemented in Milestone 1 (Milestone 2+)** |

## Policy Rules

- **No scraping**: Protected storefront HTML pages are never fetched, parsed, or bypassed.
- **No invented endpoints**: Connectors only call documented, authorized API endpoints.
- **No silent fallbacks to mock data**: Unconfigured or pending connectors return structured unavailable states with exact reasons.
