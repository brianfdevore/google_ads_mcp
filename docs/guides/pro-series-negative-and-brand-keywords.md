# Pro-Series Campaigns: Negative Keywords & Brand Strategy

**Date:** 2026-01-25  
**Campaigns:** Pro-Series SSDNA & Pro-Series SSC

---

## Executive Summary

This document outlines the negative keyword strategy and brand/competitive keyword opportunities for the new Pro-Series campaigns.

### Key Decisions:
1. **Use existing account-level negative keyword lists** (3 shared lists with 417 total negatives)
2. **Add competitor brand protection** (Skid Steer Doors of North America)
3. **Add valuable generic keywords** ("skid steer door", "skid steer doors")
4. **Add brand keywords** ("skidsteercabs", "skid steer cabs")

---

## 1. Existing Negative Keyword Lists

### Account-Level Shared Lists (Apply to Both Campaigns):

#### **"Shared Negatives" (145 keywords)**
- **Purpose:** General account-level exclusions
- **Key Categories:**
  - Machine sales: "bobcat for sale", "skid steer for sale", "excavator for sale"
  - Job seekers: "jobs", "careers", "employment", "salary"
  - Research/info: "how to", "tutorial", "guide", "definition"
  - Retailers: "amazon", "ebay", "walmart", "alibaba"
  - DIY/homemade: "homemade grapple", "homemade bucket"
  - Pricing research: "bobcat cost", "bobcat prices"

#### **"Low" (227 keywords)**
- **Purpose:** Product-specific exclusions
- **Key Categories:**
  - Specific models we don't carry
  - OEM part numbers (100+ part numbers)
  - Competitor products (Eterra attachments)
  - Wrong product types: "12 volt heater", "cab heater", "backup camera"
  - Generic terms: "aftermarket cab enclosure"

#### **"Mid" (45 keywords)**
- **Purpose:** Medium-priority exclusions
- **Key Categories:**
  - Wrong equipment: "mini excavator", "tractor cab enclosure"
  - Attachments: "grapple", "log splitter", "stump grinder"
  - Specific models: "bobcat 743", "case 1840"

### **Recommendation:** ✅ **Apply all 3 shared lists to both new campaigns**

---

## 2. Competitor Brand Protection

### Main Competitor: **Skid Steer Doors of North America**
- **Website:** https://skidsteerdoors.com/
- **Brand variations people search for:**
  - "skid steer doors north america"
  - "skidsteerdoors"
  - "skid steer doors of north america"

### **Problem:**
These are **valuable generic keywords** that we WANT to bid on:
- "skid steer door" ✅ (generic product term)
- "skid steer doors" ✅ (generic product term)

But we DON'T want to show for:
- "skidsteerdoors" ❌ (competitor brand)
- "skid steer doors north america" ❌ (competitor brand + location)

### **Solution:**
Add campaign-level negative keywords:
```
- "skidsteerdoors" (EXACT match)
- "north america" (PHRASE match) - blocks "skid steer doors north america"
```

This allows us to bid on "skid steer door" and "skid steer doors" while blocking competitor brand searches.

---

## 3. Valuable Generic Keywords to ADD

### High-Value Generic Terms:
These are currently in the "Shared Negatives" list as EXACT match, which means we're blocking ONLY the exact term, not phrase variations.

**Current Negative (EXACT):** "skid steer"  
**What this blocks:** Only "skid steer" by itself  
**What this allows:** "skid steer door", "skid steer enclosure", "skid steer cab" ✅

### **Keywords to ADD to Both Campaigns:**

#### **Generic Product Keywords (High Priority):**
```
- "skid steer door" (PHRASE)
- "skid steer doors" (PHRASE)
- "skid steer enclosure" (PHRASE)
- "skid steer cab" (PHRASE)
- "skid steer cab door" (PHRASE)
- "skid steer cab enclosure" (PHRASE)
```

#### **Material/Safety Keywords (Medium Priority):**
```
- "polycarbonate door" (PHRASE)
- "forestry door" (PHRASE)
- "safety door" (PHRASE)
- "lexan door" (PHRASE)
```

---

## 4. Brand Keywords to ADD

### Our Brand: **SkidSteerCabs.com**

**Keywords to ADD to Both Campaigns:**
```
- "skidsteercabs" (EXACT)
- "skidsteercabs" (PHRASE)
- "skid steer cabs" (PHRASE)
- "skidsteercabs.com" (EXACT)
```

**Why:** Brand protection + capturing branded search traffic

---

## 5. Implementation Plan

### Step 1: Apply Existing Shared Negative Lists ✅
- Add "Shared Negatives" (145 keywords)
- Add "Low" (227 keywords)
- Add "Mid" (45 keywords)

### Step 2: Add Campaign-Level Competitor Negatives
```yaml
campaign_negatives:
  - text: "skidsteerdoors"
    match_type: EXACT
  - text: "north america"
    match_type: PHRASE
```

### Step 3: Add Generic Product Keywords
Add to keyword recommendations for ALL ad groups:
- "skid steer door" (PHRASE)
- "skid steer doors" (PHRASE)
- "skid steer enclosure" (PHRASE)
- "skid steer cab" (PHRASE)

### Step 4: Add Brand Keywords
Create dedicated "Brand" ad group in each campaign with:
- "skidsteercabs" (EXACT & PHRASE)
- "skid steer cabs" (PHRASE)
- "skidsteercabs.com" (EXACT)

---

## 6. Summary

### Negative Keywords:
- ✅ **417 account-level negatives** (3 shared lists)
- ✅ **2 campaign-level competitor negatives**
- ✅ **Total protection:** 419 negative keywords

### Positive Keywords to Add:
- ✅ **4 generic product keywords** (added to all ad groups)
- ✅ **4 brand keywords** (dedicated brand ad group)
- ✅ **4 material/safety keywords** (added to all ad groups)

### Expected Impact:
- **Block:** Competitor brand searches, machine sales, job seekers, DIY searches
- **Capture:** Generic product searches, material/safety searches, brand searches
- **Protect:** Brand reputation and search visibility

---

**Next Step:** Update keyword recommendations to include generic and brand keywords, then proceed with campaign structure document.

