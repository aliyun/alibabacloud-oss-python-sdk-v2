# ChangeLog - Alibaba Cloud OSS SDK for Python v2

## 版本号：1.4.2 日期：2026-12-01
### 变更内容
- Feature: Support schemaV2 in CreateTable of table bucket
- Fix: Encode copier tagging keys and values for multipart copy

## 版本号：1.4.1 日期：2026-10-19
### 变更内容
- Feature: Add vector fusion
- Feature: Add metadata table
- Feature: Add bucket storage quota
- Feature: Add MultilingualContent field to dataprocess
- Feature: Support client-level DefaultRequestHeaders config
- Update: Fall back to multipart copy on EntityTooLarge error
- Update: Remove symbolic link at temporary download path

## 版本号：1.4.0 日期：2026-08-28
### 变更内容
- Feature: Add agentic bucket
- Feature: Add dataprocess
- Feature: Add async (aio) get_object_as_stream with ranged resume
- Fix: Drop xml namespace from root tag when deserializing
- Fix: Correct __aexit__ of the async stream body reader
- Fix: Keep the user-agent marker in dataprocess, tables and vectors clients

## 版本号：1.3.2 日期：2026-07-06
### 变更内容
- Feature: Add async (aio) presigner and paginator
- Feature: Add day_of_month and auto_delete fields to inventory schedule (Monthly/Once frequency)
- Feature: Add default encoding-type url to list_object_versions
- Change: Make crcmod optional and use zlib.crc32 for select object crc check
- Fix: Handle empty security_token in credentials

## 版本号：1.3.1 日期：2026-06-04
### 变更内容
- Fix: improve resumable upload handling in the uploader

## 版本号：1.3.0 日期：2026-04-28
### 变更内容
- Feature: Add table bucket
- Feature：Add DoDataPipeLineAction api
- Feature：Add DoMetaQueryAction api

## 版本号：1.2.5 日期：2026-03-27
### 变更内容
- Feature: Add bucket object worm

## 版本号：1.2.4 日期：2026-02-05
### 变更内容
- Fix: The reset method on writers was not called

## 版本号：1.2.3 日期：2026-01-29
### 变更内容
- Feature: Inventory supports incremental inventory
- Feature: Metaquery supports Insights field

## 版本号：1.2.2 日期：2025-12-25
### 变更内容
- Feature: Add bucket overwrite config api
- Feature: Add select object api
- Feature: Add seal append object api
- Update: Bucket https configuration supports more parameters
- Update：Normalize parameter naming
- Fix: The XML name is incorrect in AccessPointVpoConfiguration

## 版本号：1.2.1 日期：2025-11-07
### 变更内容
- Update：Routing rule supports more parameters
- Update：The uploader supports progress
- Update: Mark the bucket parameter as required
- Update: ListBuckets api supports more parameters
- Update：Normalize parameter naming

## 版本号：1.2.0 日期：2025-09-19
### 变更内容
- Feature：Add async client
- Feature：Add vectors bucket
- Fix: Missing jobparameter in the restore object api

## 版本号：1.1.3 日期：2025-07-30
### 变更内容
- Break Change: change MetaQuery.media_types type to MetaQueryMediaTypes

## 版本号：1.1.2 日期：2025-06-26
### 变更内容
- Update：proxy_host supports both dictionary and string types
- Update：Meta query api supports more search condition settings
- Update：Ignore the import error for the Crypto module

## 版本号：1.1.1 日期：2025-04-25
### 变更内容
- Feature：Add list cloud boxes api and add cloud box id param
- Update：Copier supports progress
- Fix：The expiration time was incorrect

## 版本号：1.1.0 日期：2025-03-10
### 变更内容
- Feature：Add clean restored object api
- Feature：Add operation level read-write timeout
- Feature：Add operation level total timeout
- Feature：Add copier
- Fix：The issue that callback result can not be obtained
- Update：Change the type of body parameter of some api

## 版本号：1.0.2b0 日期：2025-01-03
### 变更内容
- Feature：Add bucket worm api
- Feature：Add bucket request payment api
- Feature：Add bucket style api
- Feature：Add bucket resource group api
- Feature：Add public access block api
- Feature：Add bucket access block api
- Feature：Add access point public access block api
- Feature：Add bucket transfer acceleration apiq
- Feature：Add bucket data redundancy transition api
- Feature：Add bucket tags api
- Feature：Add meta query api
- Feature：Add bucket https config api
- Fix：Uploader can not abort upload task
- Break Change: rename sse_kms_key_id to server_side_encryption_key_id

## 版本号：1.0.1.dev2 日期：2024-12-26
### 变更内容
- Feature：Downloader supports progress

## 版本号：1.0.1.dev1 日期：2024-12-19
### 变更内容
- Update：Change requires
- Update：Avoid adding accept-encoding: gzip, deflate' by default.

## 版本号：1.0.1.dev0 日期：2024-12-03
### 变更内容
- Feature：Add access point api
- Feature：Add bucket access monitor api
- Feature：Add bucket archive direct read api
- Feature：Add bucket cname api
- Feature：Add bucket cors api
- Feature：Add bucket encryption api
- Feature：Add bucket logging api
- Feature：Add bucket lifecycle api
- Feature：Add bucket policy api
- Feature：Add bucket inventory api
- Feature：Add bucket referer api
- Feature：Add bucket replication api
- Feature：Add bucket website api

## 版本号：1.0.0.dev1 日期：2024-10-11
### 变更内容
- Update：Remove unnecessary log prints

## 版本号：1.0.0.dev 日期：2024-09-26
### 变更内容
- Feature：Add credentials provider
- Feature：Add retryer
- Feature：Add signer v1 and signer v4
- Feature：Add httpclient
- Feature：Add bucket's basic, bucket acl, bucket versioning api
- Feature：Add object's api
- Feature：Add region's api
- Feature：Add service's api
- Feature：Add presigner
- Feature：Add paginator
- Feature：Add uploader and downloader
- Feature：Add file-like api
- Feature：Add encryption client
- Feature：Add is_object_exist/is_bucket_exist api
- Feature：Add put_object_from_file/get_object_to_file api
