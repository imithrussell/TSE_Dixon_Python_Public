# Generating T2 values from TSE Dixon Data

The following scripts allow you to take TSE Dixon dicom data collected at UCLH and generate quantitative T2 images. The scripts run in python, and you may need to install additional python packages are required.
This code has been written such that it can be run on exported and converted images with minimal data sorting.

To use the functions contained in these scripts the dicom files need to be converted to nifti volumes (explained in further detail in Dicom PACS Export below).
**The code can run on one subject at a time or on multiple subjects all in the same folder (please read the sections below covering dicom export and file sorting)**

Please note these functions currently work by separating data from different vendors.

**Note:** This pipeline is designed for a specific acquisition protocol and data format. It may not generalise to other datasets without modification.


## Dicom PACS Export and nifti conversion

Images exported from PACS may be exported as single slice files, with all series in one folder, and have file names made up of numbers (likely the uid), which makes it difficult to select the correct files. 
To use the below scripts the images need to be grouped by series first and the correct images series for T2 calculation selected.
 To sort the dicom files I would strongly recommend converting the dicom images to nifti volumes using the dcm2niix package developed by the Rorden lab (https://github.com/rordenlab/dcm2niix). 

If you use the following command then the files will be sorted by series with folder names that contain the pt\_id, vendor and series description:

`dcm2niix –f “%i_%m_%s_%d” “path_to_your_dicom_files”`

This results in filenames that include:
- patient ID  
- manufacturer  
- series number  
- series description  

These fields are used by the scripts to automatically identify relevant data.

**Important:**  
The scripts assume filenames follow this convention and extract the patient ID using:
` <patientID>_<...>.nii`


## Python Installation

I would recommend installing Anaconda to install the basic python packages and then using the conda prompt to additionally install any missing packages which do not come in the Anaconda package (listed below).

Python packages you may need to install: SimpleITK, pandas

Use anaconda command prompt to install these for eg. `conda install conda-forge::simpleitk` but please use google to check the correct method for the latest install

\*Only if using direct dicom images and not dcm2niix conversions (not recommended).



## File Sorting

This set of functions work by initially generating a large dataframe with basic info on each imaging series. The dataframe is then accessed to check for imaging series that match a set of parameters (e.g. patient\_id, echo\_time, etc..).

The TSE Dixon sequences need to be separated out into a folder (ideally separate vendor folders). This can be achieved manually, or by using the `sorting_files_by_filename.py` script in this repository if the suggested naming convention above was used during the dcm2niix conversion.

The outcome should be a single folder containing all of the fat and water TSE Dixon nifti volumes and json files for all subjects.

## Generating T2 and S0 images

Once the files have been converted to nifti and sorted open the `pt_data_files.py` script, and edit the lines of code under the section ‘Need to edit below fields’ to fill in:

* the path(s) to the sorted nifti files,
* the echo times being used to calculate the T2 values,
* the required image type (FAT/WATER/IP/OP etc),
* an output file path.

**Then run the entire script.**

If you’re only using data from one vendor then you may need to comment out (using # or “””comment”””) sections relating to the other vendor.

The output should save the calculated T2 images and S0 images in nifti format and a parameter table in csv format. (Please note if you rerun the script more than once you need to delete the csv table in the output folder or comment it out in the script.

The script `TSED_T2calcs_functions.py` does not need editing.

## Important Notes and Assumptions

### Echo time handling
- Echo times are read from JSON metadata in **seconds**
- T2 fitting is performed using echo times converted to **milliseconds**

The selection of images is based on exact matching of echo times.

### Filename-based patient IDs
- Patient IDs are extracted from filenames:
- These IDs are written into:
- output filenames  
- output CSV tables  

**Ensure your data is anonymised before processing**

### Vendor-specific handling
- The pipeline separates:
- Siemens data  
- Philips data  

and applies slightly different selection logic to each.

## Generating FF images


Fat fraction (FF) images can be generated from the S0 maps produced during the T2 fitting step.

This is done using the script:
'fat_fraction_function.py'

The script:
- Loads corresponding **FAT** and **WATER** S0 images for each patient  
- Computes fat fraction using: FF = FAT / (FAT + WATER)
- Saves the resulting FF image as a NIfTI file 

**Important:**
- The script assumes consistent file naming between the T2/S0 generation step and the FF calculation step  
- Both FAT and WATER S0 images must exist for each patient  
- Input data should already be anonymised, as patient IDs are derived from filenames  

The output FF images are saved in the same folder as the input S0 images.

## Notes on the fitting algorithm

### `clip_values` (optional fitting stabilisation)

If `clip_values=True` [default setting], additional steps are applied during T2 fitting to improve numerical stability and ensure valid image outputs:

- **Signal clamping (pre-fit):**  
  Input signals are clamped to a small positive minimum (e.g. `1e-6`) to avoid invalid values when taking the logarithm. This prevents `log(0)` and reduces fitting failures in low-signal regions.

- **Invalid voxel handling:**  
  Voxels with non-finite values (NaN or inf) after log transformation are excluded from fitting and set to NaN.

- **T2 value clipping (post-fit):**  
  Computed T2 values are constrained to a fixed range (e.g. `0–3000 ms`) and any remaining NaN/inf values are replaced with finite defaults. This ensures outputs are compatible with downstream processing (e.g. SimpleITK image creation).

**Note:**  
These steps improve robustness and prevent numerical errors, but may introduce bias in low-SNR regions and limit extreme T2 values.
