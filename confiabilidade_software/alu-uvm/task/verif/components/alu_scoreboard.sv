class alu_scoreboard extends uvm_scoreboard;
  `uvm_component_utils(alu_scoreboard)
  
  uvm_analysis_imp #(alu_tx, alu_scoreboard) item_collected_export;
  
  function new(string name, uvm_component parent);
    super.new(name, parent);
    item_collected_export = new("item_collected_export", this);
  endfunction

  virtual function void write(alu_tx pkt);
    bit [15:0] expected_res; // DATA_WIDTH*2
    
    case(pkt.sel_ip)
      3'b000: expected_res = pkt.data_ip_1 + pkt.data_ip_2;
      3'b001: expected_res = pkt.data_ip_1 - pkt.data_ip_2;
      3'b010: expected_res = pkt.data_ip_1 * pkt.data_ip_2;
      3'b011: expected_res = pkt.data_ip_1 << pkt.data_ip_2;
      3'b100: expected_res = pkt.data_ip_1 >> pkt.data_ip_2;
      3'b101: expected_res = pkt.data_ip_1 + 1;
      3'b110: expected_res = pkt.data_ip_1 - 1;
      default: expected_res = 0;
    endcase

    if(pkt.data_op == expected_res)
      `uvm_info("SCBD_MATCH", $sformatf("Sucesso! Sel:%0d Res:%0h", pkt.sel_ip, pkt.data_op), UVM_LOW)
    else
      `uvm_error("SCBD_MISMATCH", $sformatf("Erro! Sel:%0d Exp:%0h Obtido:%0h", pkt.sel_ip, expected_res, pkt.data_op))
  endfunction
endclass