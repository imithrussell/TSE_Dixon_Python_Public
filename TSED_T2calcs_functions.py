"""
T2 mapping utilities for TSE Dixon Data 

Note: These pipelines assume the data is already anonymised - output nifti files will contain
patient id tag 

Assumes nifti + json file input 

"""


import SimpleITK as sitk
import json
import os
import logging  
import numpy as np
import pandas as pd
import ast

logger = logging.getLogger(__name__)   # use logger to track errors


def load_nifti_file_usingsitk(nifti_path):
    
    img = sitk.ReadImage(nifti_path)
    
    return img

def load_json_file(nifti_path):
    # Load JSON metadata

    if nifti_path.endswith(".nii"):
        json_path = os.path.splitext(nifti_path)[0] + ".json"

    if os.path.exists(json_path):
        with open(json_path, 'r') as f:
            try:
                metadata = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load json file: {e}")
                raise e
    
    return metadata

def add_sitk_with_metadata(nifti_path):
    
    "Reattaches some dicom metadata to sitk nifti volume"
    
    # Load NIfTI image
    sitk_img = load_nifti_file_usingsitk(nifti_path)

    metadata = load_json_file(nifti_path)
    # Attach metadata as dictionary
    
    short_path = os.path.basename(nifti_path)
    anon_id = short_path.split("_")[0]
    
    useful_metadata = [
    # acquisition timing / parameters
    "EchoTime", "RepetitionTime", "FlipAngle",
     "Manufacturer", "ImageType",
    "SeriesDescription"
    ]
    
   
    for key in useful_metadata:
        try:
            sitk_img.SetMetaData(key, str(metadata[key]))
        except Exception as e:
            logger.error(f"Metadata wouldn't copy for {nifti_path}: {key,e}")
            raise e
    
    sitk_img.SetMetaData("PatientID", str(anon_id))
            
    return sitk_img

    

def get_acquisition_info(nifti_path, sitk_img):
    
    try:
        echo_time = sitk_img.GetMetaData("EchoTime")
        manufacturer = sitk_img.GetMetaData("Manufacturer")
        patient_id = sitk_img.GetMetaData("PatientID")
        flip_angle = sitk_img.GetMetaData("FlipAngle")  # Refocus Flip Angle
        fat_water_type = ast.literal_eval(sitk_img.GetMetaData("ImageType"))
        logger.info(f"Extracted info from {nifti_path}")
        return [{
            "filename": nifti_path,
            "echo_time": str(echo_time),
            "flip_angle": str(flip_angle),
            "fat_water": fat_water_type,
            "sitk_img": sitk_img,
            "patient_id": patient_id,
            "manufacturer": manufacturer
        }]
    except Exception as e:
        logger.error(f"Failed to extract metadata info from {nifti_path}: {e}")
        raise e


def create_files_table(folder_path):
    
    df_all_files = pd.DataFrame()
    
    for filename in os.listdir(folder_path):
        if filename.endswith(".nii"):
            if os.path.isfile(os.path.join(folder_path, filename)):
                full_file_name = os.path.join(folder_path, filename)
                sitk_img = add_sitk_with_metadata(full_file_name)
                dict_indv_file = get_acquisition_info(full_file_name, sitk_img)
                df_indv_file = pd.DataFrame(dict_indv_file)
                try:
                    df_all_files = pd.concat([df_all_files, df_indv_file], ignore_index=True)
                except Exception as e:
                    logger.error(f"Failed to combine dataframes for {filename}: {e}")
                    raise e
        
    return df_all_files


def select_necessary_images(df_all_files, required_echo_times_list, required_patient, required_fat_water, clip_values=True):
    
    fp_images = []
    echo_times = []
    final_img = 'replaced with final image'
    
    for i, row in df_all_files.iterrows():
        if row['patient_id'] == required_patient:
            print(row['patient_id'])
            if row['echo_time'] in required_echo_times_list:
                if (row['manufacturer'] == 'Philips Medical Systems' or row['manufacturer'] == 'Philips') and row['fat_water'][3] in required_fat_water:
                    sitk_img = row['sitk_img']
                    echo_time = row['echo_time']
                    filename = row['filename']
                    if filename.endswith(".nii"):  
                        echo_time = str(float(echo_time) * 1000)
                    try:
                        fp_image = sitk.GetArrayFromImage(sitk_img)
                        fp_images.append(fp_image)
                        echo_times.append(echo_time)
                        logger.info(f"Processed file {filename}: Echo Time={echo_time}")
                        final_img = sitk_img
                    except Exception as e:
                        logger.error(f"Error processing file {filename}: {e}")
                        raise e
                elif (row['manufacturer'] == 'SIEMENS' or row['manufacturer'] == 'Siemens Healthineers' or row['manufacturer'] == 'Siemens') and row['fat_water'][4] in required_fat_water:
                    sitk_img = row['sitk_img']
                    echo_time = row['echo_time']
                    filename = row['filename']
                    if filename.endswith(".nii"):
                        echo_time = str(float(echo_time) * 1000)
                    try:
                        fp_image = sitk.GetArrayFromImage(sitk_img)
                        fp_images.append(fp_image)
                        echo_times.append(echo_time)
                        logger.info(f"Processed file {filename}: Echo Time={echo_time}")
                        final_img = sitk_img
                    except Exception as e:
                        logger.error(f"Error processing file {filename}: {e}")
                        raise e
        
    # Proceed to T2 map creation
    logger.info("Creating T2 map")
    t2_map, S0_img = create_t2_map(fp_images, echo_times, clip_values)
    
    t2_map_sitk = sitk.GetImageFromArray(t2_map)
    S0_map_sitk = sitk.GetImageFromArray(S0_img)
    
    try:
        t2_map_sitk.CopyInformation(final_img)
        S0_map_sitk.CopyInformation(final_img)
        logger.info("Sitk T2 image created")
        print(echo_times)
        
        
        
        return t2_map_sitk, S0_map_sitk, echo_times
    except Exception as e:
        logger.error(f"T2 map could not copy geometrical information: {e}")
        raise e
        
            
def create_t2_map(fp_images, echo_times, clip_values = True):
    """Create T2 map using vectorized linear regression."""
    print(echo_times)
    if (len(echo_times) >= 2) and len(echo_times) == len(set(echo_times)):
        try:
                
            fp_stack = np.stack(fp_images, axis=0)  # Shape: (num_echos, slices, rows, cols)
            echo_times = np.array(echo_times)
            echo_times = echo_times.astype(float)
        
            # Reshape fp_stack to (num_pixels, num_echos)
            num_echos, slices, num_rows, num_cols = fp_stack.shape
           
            # Prepare output arrays
            slopes = np.zeros((slices, num_rows, num_cols), dtype=float)
            intercepts = np.zeros((slices, num_rows, num_cols), dtype=float)
        

            # Prepare the design matrix for linear regression
            X_design = np.vstack([-echo_times, np.ones(len(echo_times))]).T  # Negative echo times for positive slope
        
            
            for s in range(slices):
                for r in range(num_rows):
                    for c in range(num_cols):
                        
                        y = fp_stack[:, s, r, c].copy()
                        
                        if clip_values:
                            
                        # Background: if both echoes are zero → keep T2 = 0
                            if np.all(y == 0):
                                slopes[s, r, c] = np.nan
                                intercepts[s, r, c] = np.nan
                                continue
                    
                            #  Avoid log errors: clamp at tiny positive floor
                            y = np.maximum(y, 1e-6)
                
                            y_log = np.log(y)
                
                            #  Skip invalid values (NaN, inf) 
                            if not np.all(np.isfinite(y_log)):
                                slopes[s, r, c] = np.nan
                                intercepts[s, r, c] = np.nan
                                continue
                
                            #  Fit only valid voxels
                            try:
                                
                                beta = np.linalg.lstsq(X_design, y_log, rcond=None)[0]
                                slopes[s, r, c], intercepts[s, r, c] = beta
                            except:
                                slopes[s, r, c] = np.nan
                                intercepts[s, r, c] = np.nan

                        else:
                            try:
                           
         
                                y_log = np.log(y)
    
                                #  Least squares: beta = (X^T X)^(-1) X^T y
                                slopes_intercepts = np.linalg.lstsq(X_design, y_log, rcond=None)[0]
                                slopes[s, r, c], intercepts[s, r, c] = slopes_intercepts
                            except Exception:
                                slopes[s, r, c] = np.nan
                                intercepts[s, r, c] = np.nan
        
        
            # Compute T2 values
            T2_values = 1 / slopes  # Since ln(S) = -TE/T2 + ln(A)
            S0_imgs = np.exp(intercepts)
            
            if clip_values:
                T2_values = np.clip(T2_values, 0, 3000)
                T2_values = np.nan_to_num(T2_values, nan=0.0, posinf=3000.0, neginf=0.0)
                
            return T2_values, S0_imgs
        except Exception as e:
            logger.error(f"T2 map creation failed: {e}")
            raise e
    else:
        logger.error("Echo times incorrect")
        raise ValueError("TE List must contain at least two unique numeric values and no duplicates.")
    
