function ant = rf_tb_load(M)
%RF_TB_LOAD  The STL mesh of RF_TB_MESH as an Antenna Toolbox antenna, fed at the mesh edge at M.feed.
ant = customAntennaStl('FileName', M.stl, 'Units', 'm', 'UseFileAsMesh', 1);
createFeed(ant, M.feed*1e-3, 1);
end
