# Download and Convert Your Earth Engine Export

## Step 1: Download from Google Drive

1. **Go to Google Drive**: https://drive.google.com/
2. **Look for the folder**: `EarthEngine_Exports` (or check the folder name you specified)
3. **Find your file**: It should be named something like:
   - `bangalore_sentinel2_rgb.tif`
   - `bangalore_enhanced_rgb.tif`
   - Or similar (check the "description" you used in the export)
4. **Download the file** to your Downloads folder or directly to your project folder

## Step 2: Move File to Project Directory

Once downloaded, move it to your project directory:

```bash
# If it's in Downloads
mv ~/Downloads/bangalore_sentinel2_rgb.tif /Users/sriranga/mainelllll/

# Or if you downloaded it with a different name, use that name
# For example:
# mv ~/Downloads/bangalore_enhanced_rgb.tif /Users/sriranga/mainelllll/
```

## Step 3: Convert to PNG

After the file is in your project directory:

```bash
cd /Users/sriranga/mainelllll
source venv/bin/activate

# Replace with your actual filename
python convert_geotiff.py bangalore_sentinel2_rgb.tif bangalore_satellite.png
```

## Alternative: If You Can't Find the File

### Check Earth Engine Tasks
1. Go back to https://code.earthengine.google.com/
2. Click on the **"Tasks"** tab (top right)
3. Check if your export task shows:
   - ✅ **Completed** - File should be in Google Drive
   - ⏳ **Running** - Wait for it to complete
   - ❌ **Failed** - Check error message and try again

### Check Different Folders in Google Drive
- Sometimes files go to "My Drive" root
- Check "Recent" files in Google Drive
- Search for `.tif` files in Google Drive

### Re-export if Needed
If you can't find it, you can re-run the export:
1. Go back to Earth Engine Code Editor
2. Run the export code again
3. Make sure to click "Run" in the Tasks tab
4. Wait for completion and download again

## Quick Commands

Once you have the file in your project directory:

```bash
# 1. Navigate to project
cd /Users/sriranga/mainelllll

# 2. Activate virtual environment
source venv/bin/activate

# 3. Convert (replace filename with your actual file)
python convert_geotiff.py YOUR_FILENAME.tif bangalore_satellite.png

# 4. Prepare data
python prepare_bangalore_data.py bangalore_satellite.png bangalore_formatted.npy

# 5. Run planning
python bangalore_example.py bangalore_formatted.npy
```

## Finding Your File Name

If you're not sure what the file is called:
- Check Google Drive for recently added `.tif` files
- The filename usually matches the "description" you used in the export
- Default would be something like `bangalore_sentinel2_rgb.tif`

