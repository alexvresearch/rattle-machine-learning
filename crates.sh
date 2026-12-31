# The library's crates in build order, each with the ones that it uses.
crates='holdout
digests
draws
counting holdout
numeric
tables counting
wire tables
newton_steps numeric,tables
column_stats newton_steps,numeric,tables
column_choice column_stats,counting,newton_steps,numeric,tables
scaling counting,numeric,tables
linear_models counting,draws,numeric,tables,wire,matrices,squares
joint_models counting,newton_steps,numeric,tables,wire
discriminants column_stats,counting,joint_models,newton_steps,numeric,tables
elastic_net column_stats,linear_models,newton_steps,numeric,tables
reductions numeric,scaling,tables,wire,matrices,spectra
projections reductions,tables,wire
scores counting,numeric,tables
manifests digests,tables,wire
calibration counting,joint_models,numeric,scores,tables,wire
neighbor_models counting,numeric,tables,wire
cluster_models counting,draws,numeric,tables,wire
tree_models counting,draws,numeric,scores,tables,wire
model_selection counting,draws,holdout,numeric,scores,tables
early_stopping counting,model_selection,tables,tree_models
pipelines linear_models,scaling,tables,wire
mixed_tables counting,linear_models,model_selection,numeric,pipelines,scaling,scores,tables,wire'

names=$(echo "$crates" | cut -d' ' -f1)
sources=$(for name in $names; do echo "$name/src"; done)
all=$(echo $names | tr ' ' ,)

# Print the compiler's argument for each crate, and for the public one.
links() {
    echo "matrices=$PWD/linear-algebra/matrices/src/lib.rt,core,os,std"
    echo "squares=$PWD/linear-algebra/squares/src/lib.rt,core,os,std,matrices"
    echo "rotations=$PWD/linear-algebra/rotations/src/lib.rt,core,os,std,matrices"
    echo "spectra=$PWD/linear-algebra/spectra/src/lib.rt,core,os,std,matrices,rotations"
    echo "$crates" | while read -r name uses; do
        echo "$name=$PWD/$name/src/lib.rt,core,os,std${uses:+,$uses}"
    done
    echo "learning=$PWD/src/lib.rt,core,os,std,$all"
}
