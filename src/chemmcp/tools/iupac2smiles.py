import os
import logging

from ..utils.base_tool import BaseTool
from ..utils.errors import ChemMCPSearchFailError, ChemMCPApiNotFoundError
from ..tool_utils.names import pubchem_iupac2smiles
from ..tool_utils.chemspace import ChemSpace
from ..utils.mcp_app import ChemMCPManager, run_mcp_server


logger = logging.getLogger(__name__)


@ChemMCPManager.register_tool
class Iupac2Smiles(BaseTool):
    __version__ = "0.1.0"
    name = "Iupac2Smiles"
    func_name = 'convert_iupac_to_smiles'
    description = "Convert IUPAC name to SMILES string."
    implementation_description = "Uses PubChem to convert an IUPAC name to its corresponding SMILES representation. If PubChem fails and ChemSpace API is available, it will try ChemSpace as a fallback. The conversion is performed by searching the databases for the molecule and retrieving its SMILES string."
    oss_dependencies = [
        ("ChemCrow", "https://github.com/ur-whitelab/chemcrow-public", "MIT"),
        ("molbloom", "https://github.com/whitead/molbloom", "MIT"),
        ("PubChemPy", "https://github.com/mcs07/PubChemPy", "MIT")
    ]
    services_and_software = [("PubChem", "https://pubchem.ncbi.nlm.nih.gov/"), ("ChemSpace (optional)", "https://chem-space.com/")]
    categories = ["Molecule"]
    tags = ["Name Conversion", "SMILES", "IUPAC", "PubChem", "APIs", "ChemSpace"]
    required_envs = []  # ChemSpace API is optional
    code_input_sig = [('iupac', 'str', 'N/A', 'IUPAC name of the molecule')]
    text_input_sig = [('iupac', 'str', 'N/A', 'IUPAC name of the molecule')]
    output_sig = [('smiles', 'str', 'SMILES string of the molecule')]
    examples = [
        {'code_input': {'iupac': 'ethanol'}, 'text_input': {'iupac': 'ethanol'}, 'output': {'smiles': 'CCO'}},
    ]

    def _run_base(self, iupac: str) -> str:
        smi = None

        try:
            smi = pubchem_iupac2smiles(iupac, strict=True)
            logger.debug("Looking up PubChem succeeded.")
            return smi
        except ChemMCPSearchFailError as e:
            logger.debug("Looking up PubChem failed.")

        # If PubChem fails, try ChemSpace (if API key is available)
        chemspace_api_key = os.getenv("CHEMSPACE_API_KEY", None)
        if not chemspace_api_key:
            logger.debug("ChemSpace API key not provided, skipping ChemSpace lookup.")
            # Continue to the final error without ChemSpace
        else:
            try:
                chemspace = ChemSpace(chemspace_api_key)
                tmp = chemspace.convert_mol_rep(iupac, "smiles")
                smi = tmp.split(":")[1].strip()
                logger.debug("Looking up ChemSpace succeeded.")
                return smi
            except (IndexError, Exception) as e:
                logger.debug(f"Looking up ChemSpace failed: {e}")
                smi = None

        # If all methods fail, provide a helpful error message
        error_msg = f'Cannot find a matched molecule/compound for the input IUPAC name "{iupac}" from PubChem'
        if not chemspace_api_key:
            error_msg += '. You can try setting CHEMSPACE_API_KEY environment variable to enable additional database lookup'
        else:
            error_msg += ' or ChemSpace'
        error_msg += '. This may be because the input IUPAC name is not valid or the molecule is not in the available databases. Please double check the input or try other tools.'
        
        raise ChemMCPSearchFailError(error_msg) from e
        
        # If ChemSpace fails, try STOUT
        # TODO: The STOUT package is not available anymore. Should be fixed later.

        return smi


if __name__ == "__main__":
    run_mcp_server()
