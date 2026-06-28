"""
This script takes S0 images generated using TSED_T2calcs_functions and generates FF images
"""

import SimpleITK as sitk
import pandas as pd

used_TEs = ['20.0', '80.0'] # input in ms
input_folder = r"path_to_ouput_images_from_TSED_T2calcs_functions"
patient_table = pd.read_csv(r"path_to_output_csv_from_TSED_T2calcs_functions")

patient_ids = patient_table['patient_id'].unique().tolist()

sorted_TEs = sorted([float(te) for te in used_TEs])
te_str = "_".join([str(int(te)) for te in sorted_TEs])


for indv_patient in patient_ids:
    try:
        input_path_S0_FAT = input_folder + "\S0image_" + indv_patient + "_TEs_" + te_str + "_" +  "FAT" +  ".nii"
        input_path_S0_WATER = input_folder + "\S0image_" + indv_patient + "_TEs_" + te_str + "_" +  "WATER" +  ".nii"

        output_path = input_folder + "\FFimage_" + indv_patient + "_TEs_" + te_str + ".nii"
        
        fat_img_sitk = sitk.ReadImage(input_path_S0_FAT)
        water_img_sitk = sitk.ReadImage(input_path_S0_WATER)
        
        FF_sitk = fat_img_sitk / (fat_img_sitk + water_img_sitk)
        
        FF_sitk.CopyInformation(fat_img_sitk)
        
        sitk.WriteImage(FF_sitk, output_path)
    except Exception as e:
        print(f"Error for {indv_patient}: {e}")


