#include "runtime.hpp"
#include "models.inc"
const Model *catalog(unsigned &n){
 n=sizeof(models)/sizeof(*models);
 return models;
}
void initializeTables(){prepareFFT();}
