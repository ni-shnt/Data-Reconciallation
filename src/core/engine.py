import pandas as pd
import numpy as np
from src.core.session import current_session

class ReconEngine:
    @staticmethod
    def run_comparison():
        """
        Executes the comparison based on current_session state.
        Returns: None (Updates current_session.results_df)
        """
        session = current_session
        
        df_a = session.source_df.copy()
        df_b = session.target_df.copy()
        
        # 1. Apply Global Rules
        rules = session.global_rules
        
        if not rules["case_sensitive"]:
            # naive implementation: convert all string cols to lower
            df_a = df_a.map(lambda s: s.lower() if type(s) == str else s)
            df_b = df_b.map(lambda s: s.lower() if type(s) == str else s)
            
        if rules["trim_whitespace"]:
            df_a = df_a.map(lambda s: s.strip() if type(s) == str else s)
            df_b = df_b.map(lambda s: s.strip() if type(s) == str else s)
            
        # 2. Rename B columns to match A based on Mapping
        # Mapping is A -> B. We want B's cols to be named A's cols for the merge to work easily?
        # Actually, merge on keys, but for comparison we need to know which cols to compare.
        
        # Strategy: Rename Target columns to match Source columns where mapped
        # Invert mapping: B_col -> A_col
        b_to_a = {v: k for k, v in session.mappings.items()}
        df_b.rename(columns=b_to_a, inplace=True)
        
        # 3. Merge
        # Outer join to find missing in A or B
        key = session.primary_keys[0] # Single key constraint for now
        
        # Ensure key is same type
        df_a[key] = df_a[key].astype(str)
        df_b[key] = df_b[key].astype(str)
        
        merged = pd.merge(df_a, df_b, on=key, how='outer', indicator='_merge', suffixes=('_A', '_B'))
        
        # 4. Compare Mapped Columns
        results = merged.copy()
        results['STATUS'] = 'PASS' # Default
        
        # Identify Row-Level Status
        results.loc[results['_merge'] == 'left_only', 'STATUS'] = 'MISSING_IN_B'
        results.loc[results['_merge'] == 'right_only', 'STATUS'] = 'MISSING_IN_A'
        
        # Compare columns that exist in both
        mapped_cols = [k for k in session.mappings.keys() if k != key]
        
        for col in mapped_cols:
            col_a = f"{col}_A"
            col_b = f"{col}_B"
            
            if col_a not in results.columns or col_b not in results.columns:
                continue
                
            # Vectorized comparison
            # Replace NaNs for comparison if rules say so
            # For now, strict equality
            
            # Mask for rows present in both
            mask = results['_merge'] == 'both'
            
            # Extract Series and align explicitly
            # Use .copy() to avoid SettingWithCopy warnings and ensure we have independent Series
            val_a = results.loc[mask, col_a].copy()
            val_b = results.loc[mask, col_b].copy()
            
            # Ensure indices align (paranoid check)
            if not val_a.index.equals(val_b.index):
                 val_b = val_b.reindex(val_a.index)

            # Handle NaNs before comparison (treat as "NULL" string)
            val_a_filled = val_a.fillna("NULL")
            val_b_filled = val_b.fillna("NULL")
            
            # Check for Field Rules (Custom Value Map)
            field_rule = session.field_rules.get(col, {})
            value_map = field_rule.get('value_map', {})
            
            # Numeric Tolerance Check
            field_tolerance = field_rule.get("numeric_tolerance", 0.0)
            global_tolerance = session.global_rules.get("numeric_tolerance", 0.0)
            
            # Use field specific if set (>0), else global. 
            # If user explicitly wants 0 tolerance for a specific field while global is 0.1, 
            # they can set it to 0. But 0 usually means "not set" or "exact".
            # Logic: If field tolerance is set (meaning we saved it), we use it. 
            # But we saved 0.0 as default in UI. 
            # Let's assume: If field tolerance > 0 OR if we change UI to allow -1 as 'default'.
            # For now simple logic: max(field, global)? No. Field should override.
            # But saving 0.0 is ambiguous.
            
            # Let's use logic: If field_tolerance > 0, use it. If 0, use global?
            # User wants "Row wise setup". Usually specific overrides general.
            # If I set specific row to 0.5, I want 0.5.
            # If I leave it 0, I probably want global.
            
            numeric_tolerance = field_tolerance if field_tolerance > 0 else global_tolerance
            is_numeric = False
            
            # Helper to check if series is numeric
            if pd.api.types.is_numeric_dtype(val_a_filled) and pd.api.types.is_numeric_dtype(val_b_filled):
                 is_numeric = True
            
            if value_map:
                # Apply map. Convert to string to ensure matching if map keys are strings
                # map() can produce NaNs if key not found (if input is Series), so we fillna with original
                val_a_mapped = val_a_filled.map(value_map).fillna(val_a_filled)
                mismatch_mask = val_a_mapped != val_b_filled
            elif is_numeric and numeric_tolerance > 0:
                 # Use numpy isclose with tolerance
                 # Must align series exactly or verify indices match (which we did)
                 # isclose returns boolean array.
                 # NaNs handling: isclose(nan, nan) is False by default unless equal_nan=True.
                 # We already filled NaNs? No, we filled with "NULL" string before? 
                 # Wait, line 83/84 fills with "NULL".
                 # If we are numeric, we shouldn't have filled with "NULL". 
                 
                 # Optimization: Only fillna("NULL") if NOT numeric or if we want to treat NaN as a string
                 # Let's refector lines 83-84 locally
                 
                 # Re-fetch raw values for numeric comparison to avoid "NULL" string pollution
                 raw_a = results.loc[mask, col_a]
                 raw_b = results.loc[mask, col_b]
                 
                 # Check for equality with tolerance, treating NaNs as equal if both are NaN
                 close_mask = np.isclose(raw_a, raw_b, atol=numeric_tolerance, equal_nan=True)
                 mismatch_mask = ~close_mask # Invert because we WANT mismatches
            else:
                 mismatch_mask = val_a_filled != val_b_filled
            
            # Mark Cell Failures
            # Update the main results DF based on partial failure
            # We align mismatch_mask boolean series to the results index
            fail_indices = mismatch_mask[mismatch_mask].index
            results.loc[fail_indices, 'STATUS'] = 'FAIL'
            
            # Store diff info for UI coloring
            # We add a boolean column for each comparison
            results[f'{col}_DIFF'] = mismatch_mask & mask # Only mark as diff if both exist (mask=True)
            
        # --- Reorder Columns ---
        # 1. STATUS
        # 2. Key(s)
        # 3. Mapped Columns Interleaved (Col1_A, Col1_B, Col2_A, Col2_B...)
        # 4. Unmapped / Extra columns
        # 5. _DIFF columns (optional, maybe keep at end)
        
        ordered_cols = ['STATUS'] + session.primary_keys
        
        # Interleave mapped columns
        for col in mapped_cols:
            col_a = f"{col}_A"
            col_b = f"{col}_B"
            if col_a in results.columns: ordered_cols.append(col_a)
            if col_b in results.columns: ordered_cols.append(col_b)
            
        # Add remaining columns (like _DIFF or unmapped)
        existing_cols = results.columns.tolist()
        remaining = [c for c in existing_cols if c not in ordered_cols]
        
        # We might want to exclude _merge or keep it for debugging
        if '_merge' in remaining: remaining.remove('_merge')
        
        # Sort remaining to keep _DIFFs together or at end
        remaining.sort()
        
        final_cols = ordered_cols + remaining
        
        # Ensure all cols exist
        final_cols = [c for c in final_cols if c in results.columns]
        
        session.results_df = results[final_cols]
        return session.results_df
