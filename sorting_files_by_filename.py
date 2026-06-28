
"""
Functions to sort data after running through dcm2niix, based on filenames 
** For UCLH TSE Dixon Data - will likely not work on data collected elsewhere as filenames and multiple
image sets may match names  **

"""

import os
import shutil 


# /// *** edit file paths below *** \\\
    
# folder path to output of nifti data 
all_files = r"path_to_nifti_files"

# create folders for outputs
si_files = r"path_to_Siemens_data_in_nifti_format"
ph_files = r"path_to_philips_data_in_nifti_format"

# edit if file names different 
def nifti_file_sort(all_files_path):
    
    
    os.makedirs(si_files, exist_ok=True)
    os.makedirs(ph_files, exist_ok=True)

    
    for file in os.listdir(all_files_path):
        
        full_path = os.path.join(all_files_path, file)
        if os.path.isfile(full_path):
            if 'mDixon' in file or 'tse_dixon' in file:
                if '_Si_' in file:
                    if '_W' in file or '_F' in file:
                        shutil.copy2(full_path, os.path.join(si_files, file))
                elif '_Ph_' in file:
                    if 'Cor_obl' in file:
                        shutil.copy2(full_path, os.path.join(ph_files, file))

# //// **** run the line below to sort files (remove #) *** \\\\
#nifti_file_sort(all_files)

