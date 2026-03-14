+define+WT_DCACHE

+incdir+${CVA6_HOME}/core/include/
+incdir+${CVA6_HOME}/common/local/util/
+incdir+${CVA6_HOME}/core/cvfpu/src/common_cells/include/

${CVA6_HOME}/core/include/config_pkg.sv
${CVA6_HOME}/core/include/cv64a6_imafdc_sv39_config_pkg.sv
// Broken (?) dependencies in packages:
//    - include/ariane_pkg.sv is dependent on src/riscv-dbg/src/dm_pkg.sv
//      (ariane should not depend on debug-module)
${CVA6_HOME}/core/include/riscv_pkg.sv
// TODO: should not be needed.
${CVA6_HOME}/corev_apu/riscv-dbg/src/dm_pkg.sv
${CVA6_HOME}/core/include/ariane_pkg.sv
// TODO: ariane_axi_pkg is dependent on this.
${CVA6_HOME}/vendor/pulp-platform/axi/src/axi_pkg.sv

// Packages
${CVA6_HOME}/corev_apu/tb/ariane_axi_pkg.sv
${CVA6_HOME}/corev_apu/tb/axi_intf.sv
${CVA6_HOME}/core/include/wt_cache_pkg.sv
${CVA6_HOME}/core/include/std_cache_pkg.sv
${CVA6_HOME}/core/include/instr_tracer_pkg.sv
${CVA6_HOME}/core/include/build_config_pkg.sv
${CVA6_HOME}/core/include/aes_pkg.sv

//CVXIF
${CVA6_HOME}/core/cvxif_issue_register_commit_if_driver.sv
${CVA6_HOME}/core/cvxif_example/include/cvxif_instr_pkg.sv
${CVA6_HOME}/core/cvxif_fu.sv
${CVA6_HOME}/core/cvxif_compressed_if_driver.sv
${CVA6_HOME}/core/cvxif_example/cvxif_example_coprocessor.sv
${CVA6_HOME}/core/cvxif_example/instr_decoder.sv

// Common Cells
${CVA6_HOME}/core/cvfpu/src/common_cells/src/cf_math_pkg.sv
${CVA6_HOME}/core/cvfpu/src/common_cells/src/fifo_v3.sv
${CVA6_HOME}/core/cva6_fifo_v3.sv
${CVA6_HOME}/core/cvfpu/src/common_cells/src/lfsr.sv
${CVA6_HOME}/core/cvfpu/src/common_cells/src/lzc.sv
${CVA6_HOME}/core/cvfpu/src/common_cells/src/rr_arb_tree.sv
${CVA6_HOME}/core/cvfpu/src/common_cells/src/shift_reg.sv
${CVA6_HOME}/core/cvfpu/src/common_cells/src/unread.sv
${CVA6_HOME}/core/cvfpu/src/common_cells/src/popcount.sv
${CVA6_HOME}/core/cvfpu/src/common_cells/src/exp_backoff.sv

// Common Cells for example coprocessor
${CVA6_HOME}/core/cvfpu/src/common_cells/src/counter.sv
${CVA6_HOME}/core/cvfpu/src/common_cells/src/delta_counter.sv

// Floating point unit
${CVA6_HOME}/core/cvfpu/src/fpnew_pkg.sv
${CVA6_HOME}/core/cvfpu/src/fpnew_cast_multi.sv
${CVA6_HOME}/core/cvfpu/src/fpnew_classifier.sv
${CVA6_HOME}/core/cvfpu/src/fpnew_divsqrt_multi.sv
${CVA6_HOME}/core/cvfpu/src/fpnew_fma_multi.sv
${CVA6_HOME}/core/cvfpu/src/fpnew_fma.sv
${CVA6_HOME}/core/cvfpu/src/fpnew_noncomp.sv
${CVA6_HOME}/core/cvfpu/src/fpnew_opgroup_block.sv
${CVA6_HOME}/core/cvfpu/src/fpnew_opgroup_fmt_slice.sv
${CVA6_HOME}/core/cvfpu/src/fpnew_opgroup_multifmt_slice.sv
${CVA6_HOME}/core/cvfpu/src/fpnew_rounding.sv
${CVA6_HOME}/core/cvfpu/src/fpnew_top.sv
${CVA6_HOME}/core/cvfpu/src/fpu_div_sqrt_mvp/hdl/defs_div_sqrt_mvp.sv
${CVA6_HOME}/core/cvfpu/src/fpu_div_sqrt_mvp/hdl/control_mvp.sv
${CVA6_HOME}/core/cvfpu/src/fpu_div_sqrt_mvp/hdl/div_sqrt_top_mvp.sv
${CVA6_HOME}/core/cvfpu/src/fpu_div_sqrt_mvp/hdl/iteration_div_sqrt_mvp.sv
${CVA6_HOME}/core/cvfpu/src/fpu_div_sqrt_mvp/hdl/norm_div_sqrt_mvp.sv
${CVA6_HOME}/core/cvfpu/src/fpu_div_sqrt_mvp/hdl/nrbd_nrsc_mvp.sv
${CVA6_HOME}/core/cvfpu/src/fpu_div_sqrt_mvp/hdl/preprocess_mvp.sv
${CVA6_HOME}/core/cvfpu/src/fpnew_divsqrt_th_64_multi.sv
${CVA6_HOME}/core/cvfpu/vendor/openc910/C910_RTL_FACTORY/gen_rtl/vfdsu/rtl/ct_vfdsu_top.v
${CVA6_HOME}/core/cvfpu/vendor/openc910/C910_RTL_FACTORY/gen_rtl/vfdsu/rtl/ct_vfdsu_scalar_dp.v
${CVA6_HOME}/core/cvfpu/vendor/openc910/C910_RTL_FACTORY/gen_rtl/clk/rtl/gated_clk_cell.v
${CVA6_HOME}/core/cvfpu/vendor/openc910/C910_RTL_FACTORY/gen_rtl/vfdsu/rtl/ct_vfdsu_ctrl.v
${CVA6_HOME}/core/cvfpu/vendor/openc910/C910_RTL_FACTORY/gen_rtl/vfdsu/rtl/ct_vfdsu_double.v
${CVA6_HOME}/core/cvfpu/vendor/openc910/C910_RTL_FACTORY/gen_rtl/vfdsu/rtl/ct_vfdsu_prepare.v
${CVA6_HOME}/core/cvfpu/vendor/openc910/C910_RTL_FACTORY/gen_rtl/vfdsu/rtl/ct_vfdsu_srt.v
${CVA6_HOME}/core/cvfpu/vendor/openc910/C910_RTL_FACTORY/gen_rtl/vfdsu/rtl/ct_vfdsu_round.v
${CVA6_HOME}/core/cvfpu/vendor/openc910/C910_RTL_FACTORY/gen_rtl/vfdsu/rtl/ct_vfdsu_pack.v
${CVA6_HOME}/core/cvfpu/vendor/openc910/C910_RTL_FACTORY/gen_rtl/vfdsu/rtl/ct_vfdsu_ff1.v
${CVA6_HOME}/core/cvfpu/vendor/openc910/C910_RTL_FACTORY/gen_rtl/vfdsu/rtl/ct_vfdsu_srt_radix16_with_sqrt.v
${CVA6_HOME}/core/cvfpu/vendor/openc910/C910_RTL_FACTORY/gen_rtl/vfdsu/rtl/ct_vfdsu_srt_radix16_bound_table.v

// Top-level source files (not necessarily instantiated at the top of the cva6).
${CVA6_HOME}/corev_apu/src/ariane.sv
${CVA6_HOME}/core/cva6.sv
${CVA6_HOME}/core/alu_wrapper.sv
${CVA6_HOME}/core/alu.sv
// Note: depends on fpnew_pkg, above
${CVA6_HOME}/core/fpu_wrap.sv
${CVA6_HOME}/core/branch_unit.sv
${CVA6_HOME}/core/compressed_decoder.sv
${CVA6_HOME}/core/controller.sv
${CVA6_HOME}/core/csr_buffer.sv
${CVA6_HOME}/core/csr_regfile.sv
${CVA6_HOME}/core/decoder.sv
${CVA6_HOME}/core/ex_stage.sv
${CVA6_HOME}/core/instr_realign.sv
${CVA6_HOME}/core/id_stage.sv
${CVA6_HOME}/core/issue_read_operands.sv
${CVA6_HOME}/core/issue_stage.sv
${CVA6_HOME}/core/load_unit.sv
${CVA6_HOME}/core/load_store_unit.sv
${CVA6_HOME}/core/lsu_bypass.sv
${CVA6_HOME}/core/mult.sv
${CVA6_HOME}/core/multiplier.sv
${CVA6_HOME}/core/serdiv.sv
${CVA6_HOME}/core/perf_counters.sv
${CVA6_HOME}/core/ariane_regfile_ff.sv
// NOTE: scoreboard.sv modified for DSIM (unchanged for other simulators)
${CVA6_HOME}/core/scoreboard.sv
${CVA6_HOME}/core/store_buffer.sv
${CVA6_HOME}/core/amo_buffer.sv
${CVA6_HOME}/core/store_unit.sv
${CVA6_HOME}/core/commit_stage.sv
${CVA6_HOME}/core/axi_shim.sv
${CVA6_HOME}/core/cva6_rvfi_probes.sv
${CVA6_HOME}/core/cva6_rvfi.sv
${CVA6_HOME}/core/raw_checker.sv
${CVA6_HOME}/core/aes.sv

// What is "frontend"?
${CVA6_HOME}/core/frontend/btb.sv
${CVA6_HOME}/core/frontend/bht.sv
${CVA6_HOME}/core/frontend/ras.sv
${CVA6_HOME}/core/frontend/instr_scan.sv
${CVA6_HOME}/core/frontend/instr_queue.sv
${CVA6_HOME}/core/frontend/frontend.sv

// Cache subsystem
${CVA6_HOME}/core/cache_subsystem/wt_dcache_ctrl.sv
${CVA6_HOME}/core/cache_subsystem/wt_dcache_mem.sv
${CVA6_HOME}/core/cache_subsystem/wt_dcache_missunit.sv
${CVA6_HOME}/core/cache_subsystem/wt_dcache_wbuffer.sv
${CVA6_HOME}/core/cache_subsystem/wt_dcache.sv
${CVA6_HOME}/core/cache_subsystem/cva6_icache.sv
${CVA6_HOME}/core/cache_subsystem/wt_cache_subsystem.sv
${CVA6_HOME}/core/cache_subsystem/wt_axi_adapter.sv

// Physical Memory Protection
// NOTE: pmp.sv modified for DSIM (unchanged for other simulators)
${CVA6_HOME}/core/pmp/src/pmp.sv
${CVA6_HOME}/core/pmp/src/pmp_entry.sv
${CVA6_HOME}/core/pmp/src/pmp_data_if.sv

// Tracer (behavioral code, not RTL)
${CVA6_HOME}/common/local/util/instr_tracer.sv
${CVA6_HOME}/common/local/util/tc_sram_wrapper.sv
${CVA6_HOME}/vendor/pulp-platform/tech_cells_generic/src/rtl/tc_sram.sv
${CVA6_HOME}/common/local/util/sram.sv
${CVA6_HOME}/common/local/util/sram_cache.sv

// MMU Sv39
${CVA6_HOME}/core/cva6_mmu/cva6_mmu.sv
${CVA6_HOME}/core/cva6_mmu/cva6_ptw.sv
${CVA6_HOME}/core/cva6_mmu/cva6_tlb.sv
${CVA6_HOME}/core/cva6_mmu/cva6_shared_tlb.sv

// axi auto matic
${CVA6_HOME}/core/cvfpu/src/common_cells/src/stream_arbiter.sv
${CVA6_HOME}/core/cvfpu/src/common_cells/src/stream_arbiter_flushable.sv
${CVA6_HOME}/corev_apu/src/axi_riscv_atomics/src/axi_riscv_atomics_wrap.sv
${CVA6_HOME}/corev_apu/src/axi_riscv_atomics/src/axi_riscv_atomics.sv
${CVA6_HOME}/corev_apu/src/axi_riscv_atomics/src/axi_res_tbl.sv
${CVA6_HOME}/corev_apu/src/axi_riscv_atomics/src/axi_riscv_amos.sv
${CVA6_HOME}/corev_apu/src/axi_riscv_atomics/src/axi_riscv_amos_alu.sv
${CVA6_HOME}/corev_apu/src/axi_riscv_atomics/src/axi_riscv_lrsc.sv